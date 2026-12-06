"""Health check endpoint."""

from fastapi import APIRouter

from app.config import get_settings
from app.database import get_db
from app.parsers.landmark_extractor import get_spacy_nlp


router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
async def health_check():
    settings = get_settings()
    _nlp, spacy_mode = get_spacy_nlp()

    db_ok = False
    address_count = 0
    try:
        with get_db() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM addresses").fetchone()
            address_count = int(row["cnt"]) if row else 0
            db_ok = True
    except Exception:
        db_ok = False

    return {
        "status": "ok" if db_ok else "degraded",
        "app": settings.app_name,
        "database": "sqlite_connected" if db_ok else "error",
        "stored_addresses": address_count,
        "nlp_pipeline": spacy_mode,
        "geocoder": "nominatim",
        "landmark_provider": "overpass",
        "confidence_weights": {
            "completeness": settings.weight_completeness,
            "landmark_match": settings.weight_landmark_match,
            "geo_consistency": settings.weight_geo_consistency,
            "geocoding_quality": settings.weight_geocoding_quality,
        },
    }
