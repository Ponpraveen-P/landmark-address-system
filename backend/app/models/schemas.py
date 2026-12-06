"""Pydantic request/response schemas for LandmarkLocate REST API."""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


ComponentStatus = Literal["found", "missing", "ambiguous"]
ConfidenceLabel = Literal["High", "Medium", "Low"]
VerificationStatus = Literal["Pending", "Confirmed", "Corrected", "Rejected"]


class AnalyzeRequest(BaseModel):
    address: str = Field(..., min_length=3, max_length=600, description="Unstructured Indian address text")
    customer_name: Optional[str] = Field(default=None, max_length=120)
    customer_phone: Optional[str] = Field(default=None, max_length=30)
    save_to_db: bool = Field(default=True)
    is_sample: bool = Field(default=False)
    include_route: bool = Field(default=True)

    @field_validator("address")
    @classmethod
    def validate_non_empty_address(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Address must contain at least 3 non-whitespace characters.")
        return cleaned


class ParseRequest(BaseModel):
    address: str = Field(..., min_length=3, max_length=600)

    @field_validator("address")
    @classmethod
    def validate_non_empty_address(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Address must contain at least 3 non-whitespace characters.")
        return cleaned


class LandmarkMatchRequest(BaseModel):
    landmarks: List[Dict[str, Any]] = Field(default_factory=list)
    landmark_name: Optional[str] = None
    landmark_type: Optional[str] = "other"
    center_lat: float = Field(..., ge=-90.0, le=90.0)
    center_lng: float = Field(..., ge=-180.0, le=180.0)
    radius_m: int = Field(default=3500, ge=200, le=15000)


class GeocodeRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=400)
    structured: Optional[Dict[str, Optional[str]]] = None
    limit: int = Field(default=5, ge=1, le=10)


class ComponentDetail(BaseModel):
    value: Optional[str] = None
    status: ComponentStatus = "missing"


class ExtractedLandmark(BaseModel):
    raw_text: str
    relation: Optional[str] = None
    landmark_name: str
    landmark_type: str = "other"
    osm_matched: bool = False
    osm_id: Optional[str] = None
    osm_name: Optional[str] = None
    osm_tags: Dict[str, Any] = Field(default_factory=dict)
    lat: Optional[float] = None
    lng: Optional[float] = None
    distance_to_candidate_m: Optional[float] = None
    match_score: float = 0.0
    alternatives: List[Dict[str, Any]] = Field(default_factory=list)


class ParsedComponents(BaseModel):
    house_no: ComponentDetail = Field(default_factory=ComponentDetail)
    street: ComponentDetail = Field(default_factory=ComponentDetail)
    area: ComponentDetail = Field(default_factory=ComponentDetail)
    city: ComponentDetail = Field(default_factory=ComponentDetail)
    district: ComponentDetail = Field(default_factory=ComponentDetail)
    state: ComponentDetail = Field(default_factory=ComponentDetail)
    pin: ComponentDetail = Field(default_factory=ComponentDetail)
    landmarks: List[ExtractedLandmark] = Field(default_factory=list)
    formatted_address: Optional[str] = None
    tokens: List[Dict[str, Any]] = Field(default_factory=list)


class CleaningDiffItem(BaseModel):
    original: str
    normalized: str
    reason: str


class CleaningResult(BaseModel):
    original_address: str
    cleaned_address: str
    diff_items: List[CleaningDiffItem] = Field(default_factory=list)
    spacy_mode: str = "spacy_entity_ruler"


class GeocodingCandidate(BaseModel):
    id: Optional[int] = None
    rank_order: int
    is_selected: bool = False
    provider: str = "nominatim"
    query_used: str
    display_name: str
    lat: float
    lng: float
    osm_type: Optional[str] = None
    osm_id: Optional[str] = None
    place_rank: Optional[int] = None
    address_type: Optional[str] = None
    importance: Optional[float] = None
    boundingbox: Optional[List[str]] = None
    candidate_score: int = 0
    distance_to_landmarks_m: Optional[float] = None
    landmark_distances: List[Dict[str, Any]] = Field(default_factory=list)
    score_reason: str = ""
    raw_response: Optional[Dict[str, Any]] = None


class ConfidenceFactor(BaseModel):
    key: str
    label: str
    score: float
    max_score: float
    explanation: str


class ConfidenceBreakdown(BaseModel):
    score: int
    label: ConfidenceLabel
    is_calibrated_probability: bool = False
    disclaimer: str = (
        "Heuristic score (0-100) based on component completeness, OSM landmark proximity, "
        "geographic consistency, and geocoding granularity. Not a calibrated probability or "
        "guarantee of house-level accuracy."
    )
    factors: List[ConfidenceFactor] = Field(default_factory=list)


class RouteInfo(BaseModel):
    available: bool = False
    provider: str = "osrm"
    hub_name: str
    hub_lat: float
    hub_lng: float
    distance_m: Optional[float] = None
    duration_sec: Optional[float] = None
    geometry: List[List[float]] = Field(default_factory=list)
    message: str = ""


class FollowupQuestion(BaseModel):
    id: str
    question: str
    field: str
    options: List[str] = Field(default_factory=list)
    reason: str


class AnalyzeResponse(BaseModel):
    address_id: Optional[int] = None
    original_address: str
    cleaned_address: str
    cleaning: CleaningResult
    parsed: ParsedComponents
    landmarks: List[ExtractedLandmark]
    candidates: List[GeocodingCandidate]
    selected_candidate: Optional[GeocodingCandidate] = None
    confidence: ConfidenceBreakdown
    uncertainty_radius_m: Optional[int] = None
    warnings: List[str] = Field(default_factory=list)
    followup_questions: List[FollowupQuestion] = Field(default_factory=list)
    route: Optional[RouteInfo] = None
    verification_status: VerificationStatus = "Pending"
    provider: str = "nominatim"
    created_at: Optional[str] = None


class VerifyRequest(BaseModel):
    action: Literal["confirm", "correct_location", "add_details", "reject"]
    verified_address: Optional[str] = Field(default=None, max_length=600)
    verified_lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    verified_lng: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    selected_candidate_id: Optional[int] = None
    verified_components: Optional[Dict[str, Any]] = None
    followup_answers: Optional[Dict[str, Any]] = None
    notes: Optional[str] = Field(default=None, max_length=500)
    verified_by: str = Field(default="customer", max_length=80)
