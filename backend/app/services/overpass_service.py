"""OpenStreetMap Overpass API service for local landmark matching."""

import logging
from typing import Any, Dict, List, Optional, Tuple

import httpx
from rapidfuzz import fuzz

from app.config import get_settings
from app.models.schemas import ExtractedLandmark
from app.utils.cache import get_cached_overpass, set_cached_overpass
from app.utils.geo import haversine_distance_m


logger = logging.getLogger(__name__)

TYPE_TO_OVERPASS_FILTERS: Dict[str, List[Tuple[str, str]]] = {
    "bus_stand": [("amenity", "bus_station"), ("highway", "bus_stop")],
    "temple": [("amenity", "place_of_worship")],
    "hospital": [("amenity", "hospital"), ("amenity", "clinic"), ("healthcare", "hospital")],
    "school": [("amenity", "school"), ("amenity", "college"), ("amenity", "university")],
    "bank": [("amenity", "bank"), ("amenity", "atm")],
    "railway_station": [("railway", "station"), ("railway", "halt")],
    "market": [("amenity", "marketplace"), ("shop", "mall"), ("shop", "supermarket")],
    "police_station": [("amenity", "police")],
    "petrol_bunk": [("amenity", "fuel")],
    "government": [("amenity", "townhall"), ("office", "government"), ("amenity", "post_office")],
}


def _build_overpass_query(
    landmark_type: str,
    center_lat: float,
    center_lng: float,
    radius_m: int,
) -> str:
    filters = TYPE_TO_OVERPASS_FILTERS.get(landmark_type, [])
    clauses: List[str] = []
    if filters:
        for k, v in filters:
            clauses.append(f'  nwr(around:{radius_m},{center_lat},{center_lng})["{k}"="{v}"];')
    else:
        clauses.append(f'  nwr(around:{radius_m},{center_lat},{center_lng})["name"];')

    body = "\n".join(clauses)
    return f"[out:json][timeout:10];\n(\n{body}\n);\nout center 40;"


async def query_overpass_landmarks(
    landmark_name: str,
    landmark_type: str,
    center_lat: float,
    center_lng: float,
    radius_m: int = 3500,
) -> Tuple[List[Dict[str, Any]], bool]:
    """
    Query Overpass API around (center_lat, center_lng) for matching POIs.
    Returns (matched_elements_sorted, overpass_available).
    """
    settings = get_settings()
    cached = get_cached_overpass(landmark_name, landmark_type, center_lat, center_lng, radius_m)
    if cached is not None:
        return cached, True

    ql = _build_overpass_query(landmark_type, center_lat, center_lng, radius_m)
    endpoints = list(dict.fromkeys([
        settings.overpass_base_url,
        "https://overpass.private.coffee/api/interpreter",
        "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    ]))
    payload = None

    for endpoint in endpoints:
        try:
            async with httpx.AsyncClient(timeout=settings.overpass_timeout_sec) as client:
                candidate_resp = await client.post(
                    endpoint,
                    data={"data": ql},
                    headers={
                        "User-Agent": settings.nominatim_user_agent,
                        "Accept": "application/json",
                    },
                )

            if candidate_resp.status_code != 200:
                logger.warning("Overpass %s returned status %s for '%s'", endpoint, candidate_resp.status_code, landmark_name)
                continue

            try:
                candidate_payload = candidate_resp.json()
            except ValueError:
                logger.warning("Overpass %s returned non-JSON response for '%s'", endpoint, landmark_name)
                continue

            if not isinstance(candidate_payload, dict) or not isinstance(candidate_payload.get("elements"), list):
                logger.warning("Overpass %s returned invalid JSON structure for '%s'", endpoint, landmark_name)
                continue

            payload = candidate_payload
            break

        except (httpx.TimeoutException, httpx.HTTPError) as exc:
            logger.warning("Overpass %s failed/timed out for '%s': %s", endpoint, landmark_name, exc)

    if payload is None:
        return [], False

    elements = payload.get("elements", [])
    scored: List[Dict[str, Any]] = []

    target_lower = landmark_name.lower()
    for el in elements:
        tags = el.get("tags") or {}
        osm_name = tags.get("name") or tags.get("name:en") or tags.get("alt_name") or ""
        lat = el.get("lat") or (el.get("center") or {}).get("lat")
        lng = el.get("lon") or (el.get("center") or {}).get("lon")
        if lat is None or lng is None:
            continue

        dist_m = haversine_distance_m(center_lat, center_lng, float(lat), float(lng))

        # Compute fuzzy name score
        if osm_name:
            name_score = float(fuzz.token_set_ratio(target_lower, osm_name.lower()))
        else:
            # Generic amenity match without name gets modest score if type matches
            name_score = 45.0 if landmark_type != "other" else 10.0

        # Require reasonable name similarity unless generic type like "bus stand"
        generic_terms = {"bus stand", "bus stop", "railway station", "hospital", "school", "temple", "bank", "market"}
        is_generic = target_lower in generic_terms or len(target_lower.split()) <= 2 and any(
            g in target_lower for g in generic_terms
        )
        if name_score < 52.0 and not (is_generic and landmark_type != "other"):
            continue

        # Combined rank score favors strong name match + closer distance
        dist_bonus = max(0.0, 20.0 - (dist_m / max(radius_m, 1)) * 20.0)
        combined = round(name_score * 0.8 + dist_bonus, 2)

        scored.append(
            {
                "osm_id": f"{el.get('type', 'node')}/{el.get('id')}",
                "osm_name": osm_name or f"Unnamed {landmark_type.replace('_', ' ')}",
                "lat": float(lat),
                "lng": float(lng),
                "distance_m": dist_m,
                "name_score": round(name_score, 1),
                "match_score": combined,
                "tags": tags,
            }
        )

    scored.sort(key=lambda x: (-x["match_score"], x["distance_m"]))
    top = scored[:6]
    set_cached_overpass(landmark_name, landmark_type, center_lat, center_lng, radius_m, top)
    return top, True


async def match_extracted_landmarks(
    landmarks: List[ExtractedLandmark],
    center_lat: float,
    center_lng: float,
    radius_m: int = 3500,
) -> Tuple[List[ExtractedLandmark], bool]:
    """Enrich extracted landmarks with real OpenStreetMap Overpass POI matches."""
    if not landmarks:
        return [], True

    overpass_ok = True
    enriched: List[ExtractedLandmark] = []
    for lm in landmarks:
        matches, ok = await query_overpass_landmarks(
            landmark_name=lm.landmark_name,
            landmark_type=lm.landmark_type,
            center_lat=center_lat,
            center_lng=center_lng,
            radius_m=radius_m,
        )
        if not ok:
            overpass_ok = False

        if matches:
            best = matches[0]
            enriched.append(
                lm.model_copy(
                    update={
                        "osm_matched": True,
                        "osm_id": best["osm_id"],
                        "osm_name": best["osm_name"],
                        "osm_tags": best["tags"],
                        "lat": best["lat"],
                        "lng": best["lng"],
                        "distance_to_candidate_m": best["distance_m"],
                        "match_score": best["match_score"],
                        "alternatives": matches[1:4],
                    }
                )
            )
        else:
            enriched.append(lm.model_copy(update={"osm_matched": False, "alternatives": []}))

    return enriched, overpass_ok
