"""Geospatial utility functions (Haversine distance and bounding-box helpers)."""

import math
from typing import Optional, Tuple


EARTH_RADIUS_M = 6_371_000.0


def haversine_distance_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calculate great-circle distance between two coordinates in meters."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(EARTH_RADIUS_M * c, 2)


def bounding_box_around(
    lat: float, lng: float, radius_m: float = 3000.0
) -> Tuple[float, float, float, float]:
    """Return (south, west, north, east) bounding box around a coordinate."""
    delta_lat = math.degrees(radius_m / EARTH_RADIUS_M)
    cos_lat = max(math.cos(math.radians(lat)), 0.01)
    delta_lng = math.degrees(radius_m / (EARTH_RADIUS_M * cos_lat))
    return (lat - delta_lat, lng - delta_lng, lat + delta_lat, lng + delta_lng)


def estimate_uncertainty_radius_m(
    address_type: Optional[str],
    place_rank: Optional[int],
    has_house_no: bool,
    matched_landmarks_count: int,
    closest_landmark_m: Optional[float],
) -> int:
    """
    Estimate a conservative uncertainty radius in meters.
    Honesty rule: never report house-level radius unless house/building level is actually resolved.
    """
    if place_rank is not None:
        if place_rank >= 28 and has_house_no:
            return 60
        if place_rank >= 26:
            return 180
        if place_rank >= 22:
            return 450
        if place_rank >= 18:
            return 1200
        if place_rank >= 12:
            return 3500

    atype = (address_type or "").lower()
    if atype in {"house", "building", "residential"} and has_house_no:
        return 75
    if atype in {"road", "street", "suburb", "neighbourhood", "quarter"}:
        if matched_landmarks_count > 0 and closest_landmark_m is not None and closest_landmark_m <= 500:
            return 250
        return 600
    if atype in {"town", "city", "village", "municipality"}:
        return 2500

    if matched_landmarks_count > 0 and closest_landmark_m is not None:
        return max(200, min(1500, int(closest_landmark_m + 150)))

    return 1500
