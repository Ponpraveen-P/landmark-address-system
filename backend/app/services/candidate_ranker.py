"""Rank geocoding candidates using landmark proximity, geographic match, and OSM granularity."""

from typing import Any, Dict, List, Optional

from app.models.schemas import ExtractedLandmark, GeocodingCandidate, ParsedComponents
from app.utils.geo import haversine_distance_m


def rank_candidates(
    candidates: List[GeocodingCandidate],
    landmarks: List[ExtractedLandmark],
    parsed: ParsedComponents,
) -> List[GeocodingCandidate]:
    """
    Score and rank Nominatim candidates using:
    1. Proximity to OSM-matched landmarks (up to 45 pts)
    2. Geographic consistency with parsed city/district/PIN (up to 30 pts)
    3. OSM granularity (place_rank / importance, up to 25 pts)
    """
    if not candidates:
        return []

    matched_landmarks = [lm for lm in landmarks if lm.osm_matched and lm.lat is not None and lm.lng is not None]
    ranked: List[GeocodingCandidate] = []

    for cand in candidates:
        reasons: List[str] = []

        # 1. Landmark proximity score (max 45)
        lm_distances: List[Dict[str, Any]] = []
        avg_lm_dist: Optional[float] = None
        if matched_landmarks:
            dists: List[float] = []
            for lm in matched_landmarks:
                d = haversine_distance_m(cand.lat, cand.lng, lm.lat, lm.lng)  # type: ignore[arg-type]
                dists.append(d)
                lm_distances.append(
                    {
                        "landmark_name": lm.landmark_name,
                        "osm_name": lm.osm_name,
                        "distance_m": d,
                        "lat": lm.lat,
                        "lng": lm.lng,
                    }
                )
            avg_lm_dist = round(sum(dists) / len(dists), 1)
            if avg_lm_dist <= 250:
                lm_pts = 45
                reasons.append(f"Within {avg_lm_dist:.0f}m of matched landmark(s)")
            elif avg_lm_dist <= 600:
                lm_pts = 36
                reasons.append(f"Close ({avg_lm_dist:.0f}m) to matched landmark(s)")
            elif avg_lm_dist <= 1500:
                lm_pts = 24
                reasons.append(f"Moderate distance ({avg_lm_dist:.0f}m) from landmark(s)")
            elif avg_lm_dist <= 3500:
                lm_pts = 12
                reasons.append(f"Far ({avg_lm_dist:.0f}m) from matched landmark(s)")
            else:
                lm_pts = 0
                reasons.append(f"Very far ({avg_lm_dist:.0f}m) from landmark(s)")
        else:
            lm_pts = 15  # neutral baseline when no OSM landmark exists to compare against
            reasons.append("No OSM landmark coordinates available for proximity scoring")

        # 2. Geographic consistency with parsed city/district/PIN (max 30)
        geo_pts = 0
        display_low = cand.display_name.lower()
        raw_addr = (cand.raw_response or {}).get("address", {}) if cand.raw_response else {}
        if parsed.city.value and parsed.city.value.lower() in display_low:
            geo_pts += 15
            reasons.append(f"Matches city '{parsed.city.value}'")
        if parsed.district.value and parsed.district.value.lower() in display_low:
            geo_pts += 8
        if parsed.pin.value and (
            parsed.pin.value in display_low or raw_addr.get("postcode") == parsed.pin.value
        ):
            geo_pts += 7
            reasons.append(f"Matches PIN {parsed.pin.value}")

        # 3. Granularity / place_rank (max 25)
        rank = cand.place_rank or 16
        if rank >= 28:
            gran_pts = 25
            reasons.append("Building/house-level OSM feature")
        elif rank >= 24:
            gran_pts = 20
            reasons.append("Street-level OSM feature")
        elif rank >= 20:
            gran_pts = 14
            reasons.append("Locality/neighbourhood-level OSM feature")
        elif rank >= 15:
            gran_pts = 8
            reasons.append("Town/city-level OSM feature (approximate)")
        else:
            gran_pts = 4
            reasons.append("Region/district-level OSM feature (broad)")

        total_score = min(100, lm_pts + geo_pts + gran_pts)
        ranked.append(
            cand.model_copy(
                update={
                    "candidate_score": total_score,
                    "distance_to_landmarks_m": avg_lm_dist,
                    "landmark_distances": lm_distances,
                    "score_reason": "; ".join(reasons),
                }
            )
        )

    ranked.sort(key=lambda c: (-c.candidate_score, -(c.place_rank or 0)))
    for idx, c in enumerate(ranked, start=1):
        c.rank_order = idx
        c.is_selected = idx == 1
    return ranked
