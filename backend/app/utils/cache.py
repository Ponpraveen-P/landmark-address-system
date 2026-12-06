"""SQLite-backed cache for Nominatim geocoding and Overpass landmark lookups."""

import hashlib
import json
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from app.config import get_settings
from app.database import get_db


def _hash_key(value: str) -> str:
    return hashlib.sha256(value.strip().lower().encode("utf-8")).hexdigest()


def _is_fresh(created_at_str: str, ttl_hours: int) -> bool:
    try:
        created_at = datetime.fromisoformat(created_at_str.replace("Z", "+00:00"))
    except ValueError:
        return False
    return datetime.now(timezone.utc) - created_at < timedelta(hours=ttl_hours)


def get_cached_geocode(query_text: str, provider: str = "nominatim") -> Optional[Any]:
    settings = get_settings()
    key = _hash_key(f"{provider}:{query_text}")
    with get_db() as conn:
        row = conn.execute(
            "SELECT response_json, created_at FROM geocode_cache WHERE query_hash = ?",
            (key,),
        ).fetchone()
    if row and _is_fresh(row["created_at"], settings.cache_ttl_hours):
        return json.loads(row["response_json"])
    return None


def set_cached_geocode(query_text: str, response_data: Any, provider: str = "nominatim") -> None:
    key = _hash_key(f"{provider}:{query_text}")
    with get_db() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO geocode_cache (query_hash, query_text, provider, response_json, created_at)
            VALUES (?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
            """,
            (key, query_text, provider, json.dumps(response_data)),
        )


def get_cached_overpass(
    landmark_name: str,
    landmark_type: str,
    center_lat: float,
    center_lng: float,
    radius_m: int,
) -> Optional[Any]:
    settings = get_settings()
    raw_key = f"{landmark_name}|{landmark_type}|{round(center_lat, 3)}|{round(center_lng, 3)}|{radius_m}"
    key = _hash_key(raw_key)
    with get_db() as conn:
        row = conn.execute(
            "SELECT response_json, created_at FROM overpass_cache WHERE query_hash = ?",
            (key,),
        ).fetchone()
    if row and _is_fresh(row["created_at"], settings.cache_ttl_hours):
        return json.loads(row["response_json"])
    return None


def set_cached_overpass(
    landmark_name: str,
    landmark_type: str,
    center_lat: float,
    center_lng: float,
    radius_m: int,
    response_data: Any,
) -> None:
    raw_key = f"{landmark_name}|{landmark_type}|{round(center_lat, 3)}|{round(center_lng, 3)}|{radius_m}"
    key = _hash_key(raw_key)
    with get_db() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO overpass_cache (
                query_hash, landmark_name, landmark_type, center_lat, center_lng,
                radius_m, response_json, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
            """,
            (
                key,
                landmark_name,
                landmark_type,
                center_lat,
                center_lng,
                radius_m,
                json.dumps(response_data),
            ),
        )
