"""Evaluation service computing parser P/R/F1, landmark accuracy, and geocoding distance errors."""

import csv
import statistics
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.config import PROJECT_ROOT, get_settings
from app.parsers.address_parser import parse_address
from app.parsers.text_cleaner import clean_address
from app.services.candidate_ranker import rank_candidates
from app.services.confidence_scorer import compute_confidence_and_warnings
from app.services.nominatim_service import geocode_parsed_address
from app.services.overpass_service import match_extracted_landmarks
from app.utils.geo import haversine_distance_m


DATASET_PATH = PROJECT_ROOT / "dataset" / "test_addresses.csv"
EVAL_FIELDS = ("house_no", "street", "area", "city", "district", "state", "pin")


def _norm(val: Optional[str]) -> str:
    return " ".join((val or "").strip().lower().split())


async def run_evaluation(
    run_geocoding: bool = False,
    limit: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Evaluate parsing (offline) and optionally live OSM geocoding + landmark matching
    against dataset/test_addresses.csv.
    """
    if not DATASET_PATH.exists():
        return {"error": f"Test dataset not found at {DATASET_PATH}"}

    settings = get_settings()
    rows: List[Dict[str, str]] = []
    with DATASET_PATH.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    if limit:
        rows = rows[:limit]

    field_stats: Dict[str, Dict[str, int]] = {
        field: {"tp": 0, "fp": 0, "fn": 0} for field in EVAL_FIELDS
    }

    landmark_total = 0
    landmark_extracted_hits = 0
    landmark_osm_matched = 0
    geocoded_count = 0
    distance_errors_m: List[float] = []
    low_confidence_count = 0
    baseline_geocoded_without_landmark = 0
    sample_results: List[Dict[str, Any]] = []

    for row in rows:
        raw_addr = row["raw_address"]
        cleaned = clean_address(raw_addr)
        parsed = parse_address(cleaned.cleaned_address)

        # Component P/R/F1
        for field in EVAL_FIELDS:
            gold = _norm(row.get(f"gt_{field}"))
            pred = _norm(getattr(parsed, field).value)
            if gold and pred:
                if gold == pred or gold in pred or pred in gold:
                    field_stats[field]["tp"] += 1
                else:
                    field_stats[field]["fp"] += 1
                    field_stats[field]["fn"] += 1
            elif pred and not gold:
                field_stats[field]["fp"] += 1
            elif gold and not pred:
                field_stats[field]["fn"] += 1

        # Landmark extraction accuracy vs ground truth landmark string
        gt_landmarks = [
            _norm(x) for x in (row.get("gt_landmarks") or "").split("|") if _norm(x)
        ]
        pred_landmarks = parsed.landmarks
        if gt_landmarks:
            landmark_total += len(gt_landmarks)
            pred_names = [_norm(lm.landmark_name) for lm in pred_landmarks]
            for g_lm in gt_landmarks:
                if any(g_lm in p_lm or p_lm in g_lm for p_lm in pred_names):
                    landmark_extracted_hits += 1

        dist_err: Optional[float] = None
        selected_conf = None
        overpass_ok = True

        if run_geocoding:
            candidates = await geocode_parsed_address(cleaned.cleaned_address, parsed, limit=5)
            anchor_lat = candidates[0].lat if candidates else None
            anchor_lng = candidates[0].lng if candidates else None
            enriched_lms = pred_landmarks
            if pred_landmarks and anchor_lat is not None and anchor_lng is not None:
                enriched_lms, overpass_ok = await match_extracted_landmarks(
                    pred_landmarks, anchor_lat, anchor_lng, radius_m=4000
                )
            landmark_osm_matched += sum(1 for lm in enriched_lms if lm.osm_matched)
            ranked = rank_candidates(candidates, enriched_lms, parsed)
            selected = ranked[0] if ranked else None
            conf, _warnings, _q = compute_confidence_and_warnings(
                parsed, enriched_lms, ranked, selected, overpass_ok
            )
            selected_conf = conf.score
            if conf.score < settings.low_confidence_threshold:
                low_confidence_count += 1

            if selected:
                geocoded_count += 1
                gt_lat_s = (row.get("gt_lat") or "").strip()
                gt_lng_s = (row.get("gt_lng") or "").strip()
                if gt_lat_s and gt_lng_s:
                    dist_err = haversine_distance_m(
                        selected.lat, selected.lng, float(gt_lat_s), float(gt_lng_s)
                    )
                    distance_errors_m.append(dist_err)
                    if dist_err <= 1000.0:
                        baseline_geocoded_without_landmark += 1

        sample_results.append(
            {
                "id": row.get("id"),
                "category": row.get("category"),
                "raw_address": raw_addr,
                "city_pred": parsed.city.value,
                "pin_pred": parsed.pin.value,
                "landmarks_extracted": [lm.landmark_name for lm in pred_landmarks],
                "distance_error_m": dist_err,
                "confidence_score": selected_conf,
            }
        )

    # Aggregate P/R/F1
    per_field_metrics: Dict[str, Dict[str, Any]] = {}
    tot_tp = tot_fp = tot_fn = 0
    for field, counts in field_stats.items():
        tp, fp, fn = counts["tp"], counts["fp"], counts["fn"]
        tot_tp += tp
        tot_fp += fp
        tot_fn += fn
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
        per_field_metrics[field] = {
            "precision": round(prec, 3),
            "recall": round(rec, 3),
            "f1": round(f1, 3),
            "tp": tp,
            "fp": fp,
            "fn": fn,
        }

    micro_p = tot_tp / (tot_tp + tot_fp) if (tot_tp + tot_fp) else 0.0
    micro_r = tot_tp / (tot_tp + tot_fn) if (tot_tp + tot_fn) else 0.0
    micro_f1 = (2 * micro_p * micro_r / (micro_p + micro_r)) if (micro_p + micro_r) else 0.0

    total_n = len(rows)
    lm_extract_acc = round(landmark_extracted_hits / landmark_total, 3) if landmark_total else None

    # Honest "delivery failure reduction" estimate ONLY when live geocoding + distance errors were run
    failure_reduction = None
    if run_geocoding and distance_errors_m:
        # Compare addresses resolved within 1000m (or flagged for low-confidence confirmation before dispatch)
        # vs naive unassisted threshold
        within_1km = sum(1 for d in distance_errors_m if d <= 1000.0)
        caught_by_low_conf = low_confidence_count
        effective_prevented = min(len(distance_errors_m), within_1km + caught_by_low_conf)
        failure_reduction = {
            "status": "computed",
            "estimated_preventable_failure_rate_pct": round(
                (effective_prevented / len(distance_errors_m)) * 100.0, 1
            ),
            "formula": "(within_1000m_count + flagged_for_verification_count) / total_evaluated_with_gt_coords * 100",
            "assumptions": [
                "Assumes deliveries within 1000m of ground truth succeed with local courier navigation.",
                "Assumes low-confidence addresses (<60) caught for pre-dispatch customer verification avoid failed first attempts.",
                "Computed strictly on the labelled test dataset; NOT an observed production delivery metric.",
            ],
        }
    else:
        failure_reduction = {
            "status": "not_enough_data",
            "estimated_preventable_failure_rate_pct": None,
            "message": "Not enough data — run live geocoding evaluation against ground-truth coordinates to compute this estimate.",
        }

    return {
        "dataset_size": total_n,
        "geocoding_evaluated": run_geocoding,
        "component_extraction": {
            "micro_precision": round(micro_p, 3),
            "micro_recall": round(micro_r, 3),
            "micro_f1": round(micro_f1, 3),
            "per_field": per_field_metrics,
        },
        "landmark_extraction_accuracy": lm_extract_acc,
        "landmark_osm_matched_count": landmark_osm_matched if run_geocoding else None,
        "geocoding_success_rate": round(geocoded_count / total_n, 3) if (run_geocoding and total_n) else None,
        "mean_distance_error_m": round(statistics.mean(distance_errors_m), 1) if distance_errors_m else None,
        "median_distance_error_m": round(statistics.median(distance_errors_m), 1) if distance_errors_m else None,
        "manual_verification_pct": round((low_confidence_count / total_n) * 100.0, 1) if (run_geocoding and total_n) else None,
        "delivery_failure_reduction_estimate": failure_reduction,
        "cases": sample_results,
    }
