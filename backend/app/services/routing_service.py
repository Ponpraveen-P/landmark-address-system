"""Optional OSRM routing service from delivery hub with graceful fallback."""

import logging
from typing import Optional

import httpx

from app.config import get_settings
from app.models.schemas import RouteInfo


logger = logging.getLogger(__name__)


async def get_hub_route(
    dest_lat: Optional[float],
    dest_lng: Optional[float],
    hub_lat: Optional[float] = None,
    hub_lng: Optional[float] = None,
    hub_name: Optional[str] = None,
) -> RouteInfo:
    settings = get_settings()
    h_lat = hub_lat if hub_lat is not None else settings.default_hub_lat
    h_lng = hub_lng if hub_lng is not None else settings.default_hub_lng
    h_name = hub_name or settings.default_hub_name

    if dest_lat is None or dest_lng is None:
        return RouteInfo(
            available=False,
            hub_name=h_name,
            hub_lat=h_lat,
            hub_lng=h_lng,
            message="No geocoded destination coordinate available for routing.",
        )

    url = (
        f"{settings.osrm_base_url.rstrip('/')}/route/v1/driving/"
        f"{h_lng},{h_lat};{dest_lng},{dest_lat}"
    )
    params = {"overview": "full", "geometries": "geojson"}

    try:
        async with httpx.AsyncClient(timeout=settings.osrm_timeout_sec) as client:
            resp = await client.get(url, params=params)
        if resp.status_code != 200:
            return RouteInfo(
                available=False,
                hub_name=h_name,
                hub_lat=h_lat,
                hub_lng=h_lng,
                message=f"Routing service returned HTTP {resp.status_code}; showing straight-line reference only.",
            )
        data = resp.json()
        routes = data.get("routes") or []
        if not routes:
            return RouteInfo(
                available=False,
                hub_name=h_name,
                hub_lat=h_lat,
                hub_lng=h_lng,
                message="No driving route found between delivery hub and destination.",
            )
        best = routes[0]
        coords = best.get("geometry", {}).get("coordinates", [])
        # GeoJSON is [lng, lat] -> Leaflet expects [lat, lng]
        lat_lng_geom = [[float(pt[1]), float(pt[0])] for pt in coords if len(pt) >= 2]
        return RouteInfo(
            available=True,
            provider="osrm",
            hub_name=h_name,
            hub_lat=h_lat,
            hub_lng=h_lng,
            distance_m=round(float(best.get("distance", 0.0)), 1),
            duration_sec=round(float(best.get("duration", 0.0)), 1),
            geometry=lat_lng_geom,
            message=f"Driving route from {h_name} via OSRM.",
        )
    except (httpx.TimeoutException, httpx.HTTPError) as exc:
        logger.info("OSRM unavailable: %s", exc)
        return RouteInfo(
            available=False,
            hub_name=h_name,
            hub_lat=h_lat,
            hub_lng=h_lng,
            message="Routing service unavailable or timed out; map shows hub-to-candidate straight-line reference.",
        )
