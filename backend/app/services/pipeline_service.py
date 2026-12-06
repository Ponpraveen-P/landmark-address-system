"""End-to-end address analysis pipeline and DB persistence."""

import json
from datetime import datetime, timezone
from typing import Optional

from app.database import get_db
from app.models.schemas import AnalyzeRequest, AnalyzeResponse
from app.parsers.address_parser import parse_address
from app.parsers.landmark_extractor import get_spacy_nlp
from app.parsers.tn_gazetteer import TN_CITY_CENTERS
from app.parsers.text_cleaner import clean_address
from app.services.candidate_ranker import rank_candidates
from app.services.confidence_scorer import compute_confidence_and_warnings
from app.services.nominatim_service import geocode_parsed_address
from app.services.overpass_service import match_extracted_landmarks
from app.services.routing_service import get_hub_route
from app.utils.geo import estimate_uncertainty_radius_m, haversine_distance_m


def _save_analysis_to_db(req: AnalyzeRequest, resp: AnalyzeResponse) -> int:
    with get_db() as conn:
        user_id: Optional[int] = None
        if req.customer_name or req.customer_phone:
            cur_u = conn.execute(
                "INSERT INTO users (name, phone, role) VALUES (?, ?, 'customer')",
                (req.customer_name or "Customer", req.customer_phone),
            )
            user_id = cur_u.lastrowid

        sel = resp.selected_candidate
        cur_a = conn.execute(
            """
            INSERT INTO addresses (
                user_id, customer_name, customer_phone,
                original_address, cleaned_address, parsed_address,
                lat, lng, confidence_score, confidence_label,
                confidence_breakdown_json, warnings_json,
                provider, verification_status, uncertainty_radius_m, is_sample
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                req.customer_name,
                req.customer_phone,
                resp.original_address,
                resp.cleaned_address,
                resp.parsed.formatted_address,
                sel.lat if sel else None,
                sel.lng if sel else None,
                resp.confidence.score,
                resp.confidence.label,
                json.dumps(resp.confidence.model_dump()),
                json.dumps(resp.warnings),
                resp.provider,
                resp.verification_status,
                resp.uncertainty_radius_m,
                1 if req.is_sample else 0,
            ),
        )
        address_id = int(cur_a.lastrowid)

        p = resp.parsed
        conn.execute(
            """
            INSERT INTO parsed_address_components (
                address_id, house_no, house_no_status, street, street_status,
                area, area_status, city, city_status, district, district_status,
                state, state_status, pin, pin_status, landmarks_json, raw_tokens_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                address_id,
                p.house_no.value,
                p.house_no.status,
                p.street.value,
                p.street.status,
                p.area.value,
                p.area.status,
                p.city.value,
                p.city.status,
                p.district.value,
                p.district.status,
                p.state.value,
                p.state.status,
                p.pin.value,
                p.pin.status,
                json.dumps([lm.model_dump() for lm in resp.landmarks]),
                json.dumps(p.tokens),
            ),
        )

        for lm in resp.landmarks:
            conn.execute(
                """
                INSERT INTO landmarks (
                    address_id, raw_text, relation, landmark_name, landmark_type,
                    osm_matched, osm_id, osm_name, osm_tags_json, lat, lng,
                    distance_to_candidate_m, match_score
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    address_id,
                    lm.raw_text,
                    lm.relation,
                    lm.landmark_name,
                    lm.landmark_type,
                    1 if lm.osm_matched else 0,
                    lm.osm_id,
                    lm.osm_name,
                    json.dumps(lm.osm_tags),
                    lm.lat,
                    lm.lng,
                    lm.distance_to_candidate_m,
                    lm.match_score,
                ),
            )

        for cand in resp.candidates:
            cur_g = conn.execute(
                """
                INSERT INTO geocoding_results (
                    address_id, rank_order, is_selected, provider, query_used,
                    display_name, lat, lng, osm_type, osm_id, place_rank,
                    address_type, importance, boundingbox_json, candidate_score,
                    distance_to_landmarks_m, score_reason, raw_response_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    address_id,
                    cand.rank_order,
                    1 if cand.is_selected else 0,
                    cand.provider,
                    cand.query_used,
                    cand.display_name,
                    cand.lat,
                    cand.lng,
                    cand.osm_type,
                    cand.osm_id,
                    cand.place_rank,
                    cand.address_type,
                    cand.importance,
                    json.dumps(cand.boundingbox) if cand.boundingbox else None,
                    cand.candidate_score,
                    cand.distance_to_landmarks_m,
                    cand.score_reason,
                    json.dumps(cand.raw_response) if cand.raw_response else None,
                ),
            )
            cand.id = int(cur_g.lastrowid)

    return address_id


async def run_full_pipeline(req: AnalyzeRequest) -> AnalyzeResponse:
    """Execute Cleaning -> Parsing -> Geocoding -> Overpass Landmarks -> Ranking -> Scoring."""
    _nlp, spacy_mode = get_spacy_nlp()

    # 1. Clean & normalize
    cleaning = clean_address(req.address)
    cleaning.spacy_mode = spacy_mode

    # 2. Parse structured components & extract landmarks
    parsed = parse_address(cleaning.cleaned_address)

    # 3. Geocode with Nominatim (structured + free-text)
    candidates = await geocode_parsed_address(cleaning.cleaned_address, parsed, limit=5)

    # 4. Determine anchor coordinate for Overpass landmark lookup
    anchor_lat: Optional[float] = None
    anchor_lng: Optional[float] = None
    if candidates:
        anchor_lat = candidates[0].lat
        anchor_lng = candidates[0].lng
    elif parsed.city.value and parsed.city.value.lower() in TN_CITY_CENTERS:
        anchor_lat, anchor_lng = TN_CITY_CENTERS[parsed.city.value.lower()]

    overpass_ok = True
    landmarks = parsed.landmarks
    if landmarks and anchor_lat is not None and anchor_lng is not None:
        landmarks, overpass_ok = await match_extracted_landmarks(
            landmarks, center_lat=anchor_lat, center_lng=anchor_lng, radius_m=4000
        )

    # 5. Rank candidates against matched landmarks
    ranked_candidates = rank_candidates(candidates, landmarks, parsed)
    selected = ranked_candidates[0] if ranked_candidates else None

    # Update landmark distances relative to the selected (top-ranked) candidate
    if selected:
        for lm in landmarks:
            if lm.osm_matched and lm.lat is not None and lm.lng is not None:
                lm.distance_to_candidate_m = haversine_distance_m(
                    selected.lat, selected.lng, lm.lat, lm.lng
                )

    # 6. Heuristic confidence score & warnings
    confidence, warnings, followup_questions = compute_confidence_and_warnings(
        parsed=parsed,
        landmarks=landmarks,
        candidates=ranked_candidates,
        selected_candidate=selected,
        overpass_available=overpass_ok,
    )

    closest_lm_dist = min(
        (lm.distance_to_candidate_m for lm in landmarks if lm.distance_to_candidate_m is not None),
        default=None,
    )
    matched_count = sum(1 for lm in landmarks if lm.osm_matched)
    uncertainty_m = (
        estimate_uncertainty_radius_m(
            address_type=selected.address_type,
            place_rank=selected.place_rank,
            has_house_no=(parsed.house_no.status == "found"),
            matched_landmarks_count=matched_count,
            closest_landmark_m=closest_lm_dist,
        )
        if selected
        else None
    )

    # 7. Optional OSRM route from hub
    route = None
    if req.include_route:
        route = await get_hub_route(
            dest_lat=selected.lat if selected else None,
            dest_lng=selected.lng if selected else None,
        )

    provider = "nominatim+overpass" if matched_count > 0 else "nominatim"
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    response = AnalyzeResponse(
        original_address=req.address,
        cleaned_address=cleaning.cleaned_address,
        cleaning=cleaning,
        parsed=parsed,
        landmarks=landmarks,
        candidates=ranked_candidates,
        selected_candidate=selected,
        confidence=confidence,
        uncertainty_radius_m=uncertainty_m,
        warnings=warnings,
        followup_questions=followup_questions,
        route=route,
        verification_status="Pending",
        provider=provider,
        created_at=now_iso,
    )

    if req.save_to_db:
        response.address_id = _save_analysis_to_db(req, response)

    return response
