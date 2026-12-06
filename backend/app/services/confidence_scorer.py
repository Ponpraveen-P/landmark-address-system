"""Documented heuristic confidence scoring, warning generation, and verification questions."""

from typing import List, Optional, Tuple

from app.config import get_settings
from app.models.schemas import (
    ConfidenceBreakdown,
    ConfidenceFactor,
    ExtractedLandmark,
    FollowupQuestion,
    GeocodingCandidate,
    ParsedComponents,
)
from app.parsers.tn_gazetteer import TN_CITY_TO_DISTRICT, TN_PIN_PREFIX_DISTRICTS


def compute_confidence_and_warnings(
    parsed: ParsedComponents,
    landmarks: List[ExtractedLandmark],
    candidates: List[GeocodingCandidate],
    selected_candidate: Optional[GeocodingCandidate],
    overpass_available: bool = True,
) -> Tuple[ConfidenceBreakdown, List[str], List[FollowupQuestion]]:
    """
    Compute an UNCALIBRATED heuristic confidence score (0-100) using configurable weights,
    along with honest warnings and targeted follow-up verification questions.
    """
    settings = get_settings()
    warnings: List[str] = []
    questions: List[FollowupQuestion] = []

    # 1. Component Completeness (default max = 35)
    w_comp = float(settings.weight_completeness)
    comp_parts = [
        (parsed.house_no.status == "found", 0.16, "house number"),
        (parsed.street.status == "found", 0.18, "street"),
        (parsed.area.status == "found", 0.16, "area/locality"),
        (parsed.city.status == "found", 0.22, "city/town"),
        (parsed.district.status == "found", 0.08, "district"),
        (parsed.state.status == "found", 0.05, "state"),
        (parsed.pin.status == "found", 0.15, "6-digit PIN"),
    ]
    comp_ratio = sum(weight for present, weight, _ in comp_parts if present)
    comp_score = round(w_comp * comp_ratio, 1)
    missing_names = [name for present, _, name in comp_parts if not present]
    comp_expl = (
        "All key components found."
        if not missing_names
        else f"Missing: {', '.join(missing_names)}."
    )

    # 2. Landmark Match Score (default max = 25)
    w_lm = float(settings.weight_landmark_match)
    if not landmarks:
        # Address without landmarks relies purely on street/PIN/city
        lm_score = round(w_lm * (0.45 if parsed.street.status == "found" else 0.2), 1)
        lm_expl = "No landmarks specified in input; relying on street/area components."
    else:
        matched = [lm for lm in landmarks if lm.osm_matched]
        match_ratio = len(matched) / len(landmarks)
        avg_dist = None
        dists = [lm.distance_to_candidate_m for lm in matched if lm.distance_to_candidate_m is not None]
        if dists:
            avg_dist = sum(dists) / len(dists)
        prox_bonus = 1.0 if (avg_dist is not None and avg_dist <= 600) else 0.7 if (avg_dist is not None and avg_dist <= 1500) else 0.4
        lm_score = round(w_lm * match_ratio * prox_bonus, 1)
        lm_expl = f"Matched {len(matched)}/{len(landmarks)} landmark(s) in OpenStreetMap."
        if not overpass_available:
            lm_expl += " (Overpass API was unreachable/timed out during lookup.)"
            warnings.append("Overpass landmark service timed out or was unreachable; landmark verification is incomplete.")
        elif len(matched) < len(landmarks):
            unmatched_names = [lm.landmark_name for lm in landmarks if not lm.osm_matched]
            warnings.append(
                f"Landmark(s) not found in OpenStreetMap near candidate area: {', '.join(unmatched_names)}."
            )

        # Ambiguous multiple OSM matches for same landmark -> follow-up question
        for idx, lm in enumerate(landmarks):
            if lm.osm_matched and lm.alternatives:
                options = [lm.osm_name or lm.landmark_name] + [
                    f"{alt['osm_name']} ({alt['distance_m']:.0f}m away)"
                    for alt in lm.alternatives[:3]
                ]
                questions.append(
                    FollowupQuestion(
                        id=f"lm_disambig_{idx}",
                        question=f"Multiple OSM matches exist for '{lm.landmark_name}'. Which one did you mean?",
                        field="landmark",
                        options=options,
                        reason="Ambiguous landmark name returned multiple OpenStreetMap POIs.",
                    )
                )

    # 3. Geographic Consistency (default max = 20)
    w_geo = float(settings.weight_geo_consistency)
    geo_ratio = 1.0
    geo_issues: List[str] = []

    if parsed.pin.status == "missing":
        geo_ratio -= 0.35
        geo_issues.append("missing PIN")
        warnings.append("Missing 6-digit PIN code; regional disambiguation is weaker.")
        questions.append(
            FollowupQuestion(
                id="missing_pin",
                question="Please provide the 6-digit postal PIN code for this address.",
                field="pin",
                options=[],
                reason="Missing PIN reduces confidence in town/locality matching.",
            )
        )
    elif parsed.pin.status == "ambiguous":
        geo_ratio -= 0.45
        geo_issues.append("malformed/ambiguous PIN")
        warnings.append("PIN code appears malformed or multiple PINs were detected.")

    if parsed.city.status == "missing" and parsed.district.status == "missing":
        geo_ratio -= 0.45
        geo_issues.append("missing city and district")
        warnings.append("City and district are missing; geocoding relied on area/landmark/PIN clues.")
        questions.append(
            FollowupQuestion(
                id="missing_city",
                question="Which city or district is this address located in?",
                field="city",
                options=["Madurai", "Chennai", "Coimbatore", "Virudhunagar", "Sivakasi", "Tiruchirappalli"],
                reason="City and district were not found in the address text.",
            )
        )

    # PIN prefix vs City/District cross-check (Tamil Nadu)
    if parsed.pin.value and len(parsed.pin.value) == 6:
        prefix = parsed.pin.value[:3]
        expected_districts = TN_PIN_PREFIX_DISTRICTS.get(prefix)
        city_dist = (
            TN_CITY_TO_DISTRICT.get(parsed.city.value.lower())
            if parsed.city.value
            else parsed.district.value
        )
        if not parsed.pin.value.startswith("6") and city_dist:
            geo_ratio -= 0.55
            geo_issues.append("non-TN PIN with TN city")
            warnings.append(
                f"PIN {parsed.pin.value} is outside Tamil Nadu (600xxx-643xxx), conflicting with {parsed.city.value or city_dist}."
            )
        elif expected_districts and city_dist and city_dist not in expected_districts:
            geo_ratio -= 0.5
            geo_issues.append("PIN/city mismatch")
            warnings.append(
                f"PIN {parsed.pin.value} (typically {', '.join(expected_districts)}) conflicts with city/district '{city_dist}'."
            )
            questions.append(
                FollowupQuestion(
                    id="pin_city_mismatch",
                    question=f"PIN {parsed.pin.value} does not match {city_dist}. Which one is correct?",
                    field="pin_or_city",
                    options=[
                        f"Keep city '{parsed.city.value or city_dist}' and correct PIN",
                        f"Keep PIN {parsed.pin.value} ({expected_districts[0]} district)",
                    ],
                    reason="Postal PIN prefix disagrees with parsed Tamil Nadu district.",
                )
            )

    # Check if matched landmarks are unusually far apart (> 4 km) -> conflicting landmarks
    matched_coords = [
        (lm.lat, lm.lng, lm.landmark_name)
        for lm in landmarks
        if lm.osm_matched and lm.lat is not None and lm.lng is not None
    ]
    if len(matched_coords) >= 2:
        from app.utils.geo import haversine_distance_m

        max_sep = 0.0
        for i in range(len(matched_coords)):
            for j in range(i + 1, len(matched_coords)):
                d = haversine_distance_m(
                    matched_coords[i][0], matched_coords[i][1],  # type: ignore[arg-type]
                    matched_coords[j][0], matched_coords[j][1],  # type: ignore[arg-type]
                )
                if d > max_sep:
                    max_sep = d
        if max_sep > 4000:
            geo_ratio -= 0.35
            geo_issues.append("conflicting landmark locations")
            warnings.append(
                f"Matched landmarks are {max_sep / 1000:.1f} km apart, suggesting conflicting or ambiguous landmarks."
            )

    geo_ratio = max(0.0, geo_ratio)
    geo_score = round(w_geo * geo_ratio, 1)
    geo_expl = (
        "City, district, and PIN prefix are mutually consistent."
        if not geo_issues
        else f"Consistency issues detected: {', '.join(geo_issues)}."
    )

    # 4. Geocoding Quality (default max = 20)
    w_gc = float(settings.weight_geocoding_quality)
    if not selected_candidate:
        gc_score = 0.0
        gc_expl = "Nominatim returned no matching geographic candidates."
        warnings.append("No geocoding candidate found in OpenStreetMap Nominatim; manual pin placement required.")
    else:
        rank = selected_candidate.place_rank or 16
        if rank >= 28 and parsed.house_no.status == "found":
            gc_ratio = 1.0
            gc_expl = "Resolved to building/house-level OSM feature."
        elif rank >= 24:
            gc_ratio = 0.8
            gc_expl = "Resolved to street-level OSM feature (approximate door position)."
            warnings.append(
                "Approximate street-level result only; exact house/door coordinate is not guaranteed by OpenStreetMap."
            )
        elif rank >= 20:
            gc_ratio = 0.6
            gc_expl = "Resolved to neighbourhood/locality centroid (approximate)."
            warnings.append(
                "Approximate locality-level result only; not house-level accuracy."
            )
        else:
            gc_ratio = 0.35
            gc_expl = "Resolved only to town/city centroid (broad approximation)."
            warnings.append(
                "Result is a broad town/city-level approximation; customer confirmation on map is strongly recommended."
            )

        if len(candidates) > 1 and (candidates[0].candidate_score - candidates[1].candidate_score) <= 8:
            gc_ratio = max(0.2, gc_ratio - 0.15)
            warnings.append("Multiple geocoding candidates scored similarly; check alternative pins on the map.")
        gc_score = round(w_gc * gc_ratio, 1)

    total_int = max(0, min(100, int(round(comp_score + lm_score + geo_score + gc_score))))
    if total_int >= settings.medium_confidence_threshold:
        label = "High"
    elif total_int >= settings.low_confidence_threshold:
        label = "Medium"
    else:
        label = "Low"

    breakdown = ConfidenceBreakdown(
        score=total_int,
        label=label,  # type: ignore[arg-type]
        is_calibrated_probability=False,
        factors=[
            ConfidenceFactor(
                key="completeness",
                label="Component Completeness",
                score=comp_score,
                max_score=w_comp,
                explanation=comp_expl,
            ),
            ConfidenceFactor(
                key="landmark_match",
                label="Landmark OSM Match & Proximity",
                score=lm_score,
                max_score=w_lm,
                explanation=lm_expl,
            ),
            ConfidenceFactor(
                key="geo_consistency",
                label="Geographic & PIN Consistency",
                score=geo_score,
                max_score=w_geo,
                explanation=geo_expl,
            ),
            ConfidenceFactor(
                key="geocoding_quality",
                label="Geocoding Granularity",
                score=gc_score,
                max_score=w_gc,
                explanation=gc_expl,
            ),
        ],
    )
    return breakdown, warnings, questions
