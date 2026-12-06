"""Unit tests for candidate ranking and heuristic confidence scoring."""

from app.models.schemas import ExtractedLandmark, GeocodingCandidate
from app.parsers.address_parser import parse_address
from app.parsers.text_cleaner import clean_address
from app.services.candidate_ranker import rank_candidates
from app.services.confidence_scorer import compute_confidence_and_warnings


def test_pin_city_mismatch_triggers_warning_and_lowers_score():
    raw = "12/4, 100 Feet Road, Gandhipuram, Coimbatore, Tamil Nadu 600001"
    cleaned = clean_address(raw).cleaned_address
    parsed = parse_address(cleaned)

    cand = GeocodingCandidate(
        rank_order=1,
        query_used=cleaned,
        display_name="Gandhipuram, Coimbatore, Tamil Nadu, 641012, India",
        lat=11.0183,
        lng=76.9688,
        place_rank=22,
        address_type="suburb",
    )
    ranked = rank_candidates([cand], parsed.landmarks, parsed)
    conf, warnings, questions = compute_confidence_and_warnings(
        parsed, parsed.landmarks, ranked, ranked[0], overpass_available=True
    )

    assert conf.is_calibrated_probability is False
    assert any("600001" in w and "Coimbatore" in w for w in warnings)
    assert any(q.id == "pin_city_mismatch" for q in questions)
    assert conf.score < 80


def test_candidate_ranker_prefers_landmark_proximity():
    raw = "No 10, Anna Nagar, Near Meenakshi Temple, Madurai 625001"
    parsed = parse_address(clean_address(raw).cleaned_address)
    matched_lm = ExtractedLandmark(
        raw_text="Near Meenakshi Temple",
        relation="near",
        landmark_name="Meenakshi Temple",
        landmark_type="temple",
        osm_matched=True,
        osm_name="Meenakshi Amman Temple",
        lat=9.9195,
        lng=78.1193,
    )
    far_cand = GeocodingCandidate(
        rank_order=1,
        query_used="q1",
        display_name="Outskirts, Madurai, Tamil Nadu, 625001",
        lat=9.9800,
        lng=78.1900,
        place_rank=20,
    )
    near_cand = GeocodingCandidate(
        rank_order=2,
        query_used="q2",
        display_name="West Masi Street, Madurai, Tamil Nadu, 625001",
        lat=9.9198,
        lng=78.1170,
        place_rank=26,
    )
    ranked = rank_candidates([far_cand, near_cand], [matched_lm], parsed)
    assert ranked[0].display_name.startswith("West Masi Street")
    assert ranked[0].is_selected is True
    assert ranked[0].candidate_score > ranked[1].candidate_score
