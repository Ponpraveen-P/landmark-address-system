"""OpenStreetMap Nominatim geocoding client with rate limiting and SQLite caching."""

import json
import logging
from typing import Any, Dict, List, Optional

import httpx

from app.config import get_settings
from app.models.schemas import GeocodingCandidate, ParsedComponents
from app.utils.cache import get_cached_geocode, set_cached_geocode
from app.utils.errors import UpstreamRateLimitError, UpstreamTimeoutError
from app.utils.rate_limiter import AsyncRateLimiter


logger = logging.getLogger(__name__)
_nominatim_limiter = AsyncRateLimiter(min_interval_sec=1.1)


async def _fetch_nominatim(params: Dict[str, Any], query_label: str) -> List[Dict[str, Any]]:
    """Execute a single Nominatim search request with cache + 1 req/sec rate limit."""
    settings = get_settings()
    _nominatim_limiter.min_interval_sec = settings.nominatim_min_interval_sec

    cache_key = json.dumps({"params": params, "q": query_label}, sort_keys=True)
    cached = get_cached_geocode(cache_key, provider="nominatim")
    if cached is not None:
        return cached

    await _nominatim_limiter.acquire()
    headers = {
        "User-Agent": settings.nominatim_user_agent,
        "Accept": "application/json",
    }
    url = f"{settings.nominatim_base_url.rstrip('/')}/search"

    try:
        async with httpx.AsyncClient(timeout=settings.nominatim_timeout_sec) as client:
            resp = await client.get(url, params=params, headers=headers)
    except httpx.TimeoutException as exc:
        raise UpstreamTimeoutError("nominatim", "Nominatim geocoding request timed out.") from exc
    except httpx.HTTPError as exc:
        logger.warning("Nominatim HTTP error for '%s': %s", query_label, exc)
        return []

    if resp.status_code == 429:
        raise UpstreamRateLimitError(
            "nominatim",
            "Nominatim rate limit (HTTP 429) reached. Please wait a few seconds and retry.",
        )
    if resp.status_code == 403:
        from app.utils.errors import AppError

        raise AppError(
            message="Nominatim rejected request (HTTP 403). Please set a valid NOMINATIM_USER_AGENT in backend/.env.",
            code="UPSTREAM_FORBIDDEN",
            status_code=502,
            details={"provider": "nominatim"},
        )
    if resp.status_code != 200:
        logger.warning("Nominatim returned status %s for '%s'", resp.status_code, query_label)
        return []

    data = resp.json()
    if isinstance(data, list):
        set_cached_geocode(cache_key, data, provider="nominatim")
        return data
    return []


async def geocode_free_text(
    query: str,
    structured: Optional[Dict[str, Optional[str]]] = None,
    limit: int = 5,
) -> List[GeocodingCandidate]:
    """Direct Nominatim lookup for /api/geocode."""
    params: Dict[str, Any] = {
        "format": "jsonv2",
        "addressdetails": 1,
        "countrycodes": "in",
        "limit": limit,
    }
    if structured and any(structured.values()):
        for key in ("street", "city", "county", "state", "postalcode"):
            if structured.get(key):
                params[key] = structured[key]
        query_label = ", ".join(v for v in structured.values() if v)
    else:
        params["q"] = query
        query_label = query

    rows = await _fetch_nominatim(params, query_label)
    return _rows_to_candidates(rows, query_label)


def _rows_to_candidates(rows: List[Dict[str, Any]], query_used: str) -> List[GeocodingCandidate]:
    candidates: List[GeocodingCandidate] = []
    for idx, row in enumerate(rows, start=1):
        try:
            lat = float(row["lat"])
            lng = float(row["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        candidates.append(
            GeocodingCandidate(
                rank_order=idx,
                provider="nominatim",
                query_used=query_used,
                display_name=row.get("display_name", query_used),
                lat=lat,
                lng=lng,
                osm_type=row.get("osm_type"),
                osm_id=str(row.get("osm_id")) if row.get("osm_id") is not None else None,
                place_rank=row.get("place_rank"),
                address_type=row.get("addresstype") or row.get("type"),
                importance=row.get("importance"),
                boundingbox=row.get("boundingbox"),
                raw_response=row,
            )
        )
    return candidates


async def geocode_parsed_address(
    cleaned_address: str,
    parsed: ParsedComponents,
    limit: int = 5,
) -> List[GeocodingCandidate]:
    """
    Build structured and free-text Nominatim queries from parsed components,
    deduplicate results, and return up to `limit` candidates.
    """
    queries: List[Dict[str, Any]] = []

    city = parsed.city.value
    district = parsed.district.value
    state = parsed.state.value or "Tamil Nadu"
    pin = parsed.pin.value
    street = parsed.street.value
    area = parsed.area.value

    # 1. Structured street + area + city query
    if (street or area) and city:
        street_part = ", ".join(p for p in [street, area] if p)
        structured_params: Dict[str, Any] = {
            "format": "jsonv2",
            "addressdetails": 1,
            "countrycodes": "in",
            "limit": limit,
            "street": street_part,
            "city": city,
            "state": state,
        }
        if pin:
            structured_params["postalcode"] = pin
        queries.append(
            {
                "params": structured_params,
                "label": f"{street_part}, {city}, {state}" + (f", {pin}" if pin else ""),
            }
        )

    # 2. Area + City + District free-text (strong fallback in India where street names vary in OSM)
    if area or city:
        parts = [p for p in [area, city, district if district != city else None, state, pin] if p]
        q_str = ", ".join(parts)
        queries.append(
            {
                "params": {
                    "format": "jsonv2",
                    "addressdetails": 1,
                    "countrycodes": "in",
                    "limit": limit,
                    "q": q_str,
                },
                "label": q_str,
            }
        )

    # 3. Landmark + City free-text query (helps when street/area isn't mapped)
    if parsed.landmarks:
        lm_name = parsed.landmarks[0].landmark_name
        lm_parts = [p for p in [lm_name, area, city or district, state] if p]
        q_lm = ", ".join(lm_parts)
        queries.append(
            {
                "params": {
                    "format": "jsonv2",
                    "addressdetails": 1,
                    "countrycodes": "in",
                    "limit": limit,
                    "q": q_lm,
                },
                "label": q_lm,
            }
        )

    # 4. Cleaned address fallback (or PIN-only fallback if city is missing)
    if not queries:
        fallback_q = cleaned_address
        if "tamil nadu" not in fallback_q.lower() and "india" not in fallback_q.lower():
            fallback_q = f"{fallback_q}, Tamil Nadu, India"
        queries.append(
            {
                "params": {
                    "format": "jsonv2",
                    "addressdetails": 1,
                    "countrycodes": "in",
                    "limit": limit,
                    "q": fallback_q,
                },
                "label": fallback_q,
            }
        )
    elif pin and not city:
        queries.append(
            {
                "params": {
                    "format": "jsonv2",
                    "addressdetails": 1,
                    "countrycodes": "in",
                    "limit": limit,
                    "postalcode": pin,
                    "country": "India",
                },
                "label": f"PIN {pin}, India",
            }
        )

    deduped: Dict[str, GeocodingCandidate] = {}
    for q in queries[:3]:  # Cap at 3 upstream calls per address to stay fast and polite
        rows = await _fetch_nominatim(q["params"], q["label"])
        for cand in _rows_to_candidates(rows, q["label"]):
            coord_key = f"{round(cand.lat, 4)}:{round(cand.lng, 4)}"
            if coord_key not in deduped:
                deduped[coord_key] = cand
        if len(deduped) >= limit and q is queries[0]:
            # Still run landmark query if landmarks exist and first query only returned broad results
            first_ranks = [c.place_rank or 0 for c in deduped.values()]
            if max(first_ranks, default=0) >= 24:
                break

    results = list(deduped.values())[:limit]
    for idx, c in enumerate(results, start=1):
        c.rank_order = idx
    return results
