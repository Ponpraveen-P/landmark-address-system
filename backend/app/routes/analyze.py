"""Endpoints for full analysis, parsing, Overpass landmark matching, and Nominatim geocoding."""

from fastapi import APIRouter, Query

from app.models.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    ExtractedLandmark,
    GeocodeRequest,
    LandmarkMatchRequest,
    ParseRequest,
)
from app.parsers.address_parser import parse_address
from app.parsers.landmark_extractor import get_spacy_nlp
from app.parsers.text_cleaner import clean_address
from app.services.nominatim_service import geocode_free_text
from app.services.overpass_service import match_extracted_landmarks, query_overpass_landmarks
from app.services.pipeline_service import run_full_pipeline
from app.services.routing_service import get_hub_route


router = APIRouter(prefix="/api", tags=["analysis"])


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_address_endpoint(payload: AnalyzeRequest) -> AnalyzeResponse:
    """Run the full landmark-aware address parsing, Overpass matching, Nominatim geocoding, and scoring pipeline."""
    return await run_full_pipeline(payload)


@router.post("/parse")
async def parse_only_endpoint(payload: ParseRequest):
    """Run text cleaning, spaCy/regex parsing, and landmark extraction without external geocoding calls."""
    _nlp, spacy_mode = get_spacy_nlp()
    cleaning = clean_address(payload.address)
    cleaning.spacy_mode = spacy_mode
    parsed = parse_address(cleaning.cleaned_address)
    return {
        "original_address": payload.address,
        "cleaned_address": cleaning.cleaned_address,
        "cleaning": cleaning.model_dump(),
        "parsed": parsed.model_dump(),
    }


@router.post("/landmarks/match")
async def match_landmarks_endpoint(payload: LandmarkMatchRequest):
    """Look up extracted or provided landmarks against OpenStreetMap Overpass around a coordinate."""
    if payload.landmarks:
        lm_models = [ExtractedLandmark(**item) for item in payload.landmarks]
        matched, overpass_ok = await match_extracted_landmarks(
            lm_models,
            center_lat=payload.center_lat,
            center_lng=payload.center_lng,
            radius_m=payload.radius_m,
        )
        return {
            "overpass_available": overpass_ok,
            "landmarks": [lm.model_dump() for lm in matched],
        }

    if payload.landmark_name:
        matches, overpass_ok = await query_overpass_landmarks(
            landmark_name=payload.landmark_name,
            landmark_type=payload.landmark_type or "other",
            center_lat=payload.center_lat,
            center_lng=payload.center_lng,
            radius_m=payload.radius_m,
        )
        return {
            "overpass_available": overpass_ok,
            "matches": matches,
        }

    return {"overpass_available": True, "landmarks": [], "matches": []}


@router.post("/geocode")
async def geocode_endpoint(payload: GeocodeRequest):
    """Direct Nominatim geocoding endpoint with rate limiting and SQLite caching."""
    candidates = await geocode_free_text(
        query=payload.query,
        structured=payload.structured,
        limit=payload.limit,
    )
    return {
        "query": payload.query,
        "count": len(candidates),
        "candidates": [c.model_dump() for c in candidates],
    }


@router.get("/route")
async def route_endpoint(
    dest_lat: float = Query(..., ge=-90.0, le=90.0),
    dest_lng: float = Query(..., ge=-180.0, le=180.0),
):
    """Compute optional OSRM driving route from default delivery hub to destination coordinate."""
    route = await get_hub_route(dest_lat=dest_lat, dest_lng=dest_lng)
    return route.model_dump()
