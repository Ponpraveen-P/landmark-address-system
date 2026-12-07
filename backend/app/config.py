"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "LandmarkLocate"
    app_env: str = "development"
    host: str = "127.0.0.1"
    port: int = 8000

    database_url: str = f"sqlite:///{(BASE_DIR / 'landmark_locate.db').as_posix()}"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # OpenStreetMap / Nominatim policy settings
    nominatim_base_url: str = "https://nominatim.openstreetmap.org"
    nominatim_user_agent: str = "LandmarkLocate-ResearchApp/1.0 (+https://openstreetmap.org/user/LandmarkLocate)"
    nominatim_min_interval_sec: float = 1.1
    nominatim_timeout_sec: float = 10.0

    # Overpass API
    overpass_base_url: str = "https://maps.vk.com/osm/tools/overpass/api/interpreter"
    overpass_timeout_sec: float = 12.0

    # Optional OSRM Routing
    osrm_base_url: str = "https://router.project-osrm.org"
    osrm_timeout_sec: float = 6.0

    # Default delivery hub (Madurai Central Hub)
    default_hub_lat: float = 9.9252
    default_hub_lng: float = 78.1198
    default_hub_name: str = "Madurai Central Hub"

    # Documented Heuristic Confidence Weights (uncalibrated heuristic, sum = 100)
    weight_completeness: int = 35
    weight_landmark_match: int = 25
    weight_geo_consistency: int = 20
    weight_geocoding_quality: int = 20

    low_confidence_threshold: int = 60
    medium_confidence_threshold: int = 80

    cache_ttl_hours: int = 168

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def sqlite_db_path(self) -> Path:
        url = self.database_url
        if url.startswith("sqlite:///"):
            raw = url.replace("sqlite:///", "", 1)
            path = Path(raw)
            if not path.is_absolute():
                return (BASE_DIR / path).resolve()
            return path
        return (BASE_DIR / "landmark_locate.db").resolve()


@lru_cache
def get_settings() -> Settings:
    return Settings()

