"""FastAPI endpoint tests (offline using TestClient + monkeypatched upstream OSM calls)."""

import pytest
from fastapi.testclient import TestClient

from app import database
from app.main import app
from app.models.schemas import ExtractedLandmark, GeocodingCandidate, RouteInfo


@pytest.fixture()
def test_client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_landmark.db"
    monkeypatch.setattr(database, "get_db_path", lambda: db_file)
    database.init_db()
    with TestClient(app) as client:
        yield client


def test_health_and_parse_endpoints(test_client):
    r_health = test_client.get("/api/health")
    assert r_health.status_code == 200
    body = r_health.json()
    assert body["status"] == "ok"
    assert body["database"] == "sqlite_connected"

    r_parse = test_client.post(
        "/api/parse",
        json={"address": "No 14, West Masi St, nr Periyar Bus Stand, Madurai 625001"},
    )
    assert r_parse.status_code == 200
    p = r_parse.json()["parsed"]
    assert p["city"]["value"] == "Madurai"
    assert p["pin"]["value"] == "625001"
    assert len(p["landmarks"]) >= 1


def test_empty_address_validation_error(test_client):
    r = test_client.post("/api/analyze", json={"address": "  "})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "VALIDATION_ERROR"


def test_full_analyze_verify_history_analytics_flow(test_client, monkeypatch):
    async def fake_geocode(_cleaned, _parsed, limit=5):
        return [
            GeocodingCandidate(
                rank_order=1,
                query_used="Kamarajar Road, Madurai, Tamil Nadu, 625001",
                display_name="Kamarajar Road, Madurai, Tamil Nadu, 625001, India",
                lat=9.9171,
                lng=78.1142,
                place_rank=26,
                address_type="road",
            )
        ]

    async def fake_overpass(landmarks, center_lat, center_lng, radius_m=4000):
        enriched = []
        for lm in landmarks:
            enriched.append(
                ExtractedLandmark(
                    raw_text=lm.raw_text,
                    relation=lm.relation,
                    landmark_name=lm.landmark_name,
                    landmark_type=lm.landmark_type,
                    osm_matched=True,
                    osm_id="node/12345",
                    osm_name="Periyar Bus Stand",
                    lat=9.9167,
                    lng=78.1135,
                    match_score=92.0,
                )
            )
        return enriched, True

    async def fake_route(dest_lat=None, dest_lng=None, **_kwargs):
        return RouteInfo(
            available=False,
            hub_name="Madurai Central Hub",
            hub_lat=9.9252,
            hub_lng=78.1198,
            message="Mock route unavailable",
        )

    monkeypatch.setattr("app.services.pipeline_service.geocode_parsed_address", fake_geocode)
    monkeypatch.setattr("app.services.pipeline_service.match_extracted_landmarks", fake_overpass)
    monkeypatch.setattr("app.services.pipeline_service.get_hub_route", fake_route)

    r_analyze = test_client.post(
        "/api/analyze",
        json={
            "address": "No 7, Kamarajar Rd, near Periyar Bus Stand, Madurai 625001",
            "customer_name": "Karthik",
        },
    )
    assert r_analyze.status_code == 200
    data = r_analyze.json()
    addr_id = data["address_id"]
    assert addr_id is not None
    assert data["confidence"]["is_calibrated_probability"] is False
    assert data["selected_candidate"]["lat"] == pytest.approx(9.9171)

    # Verify separately (must keep original_address intact)
    r_ver = test_client.post(
        f"/api/verify/{addr_id}",
        json={
            "action": "correct_location",
            "verified_address": "No 7, Kamarajar Road, Opposite Periyar Bus Stand, Madurai 625001",
            "verified_lat": 9.9169,
            "verified_lng": 78.1139,
            "notes": "Pinned exact entrance",
        },
    )
    assert r_ver.status_code == 200
    v_data = r_ver.json()
    assert v_data["status"] == "Corrected"
    assert v_data["original_address"] == "No 7, Kamarajar Rd, near Periyar Bus Stand, Madurai 625001"
    assert v_data["verified_address"].startswith("No 7, Kamarajar Road")

    # Check detail & history & analytics
    r_det = test_client.get(f"/api/addresses/{addr_id}")
    assert r_det.status_code == 200
    assert len(r_det.json()["verification_records"]) == 1

    r_hist = test_client.get("/api/addresses")
    assert r_hist.status_code == 200
    assert r_hist.json()["total"] == 1

    r_ana = test_client.get("/api/analytics/summary")
    assert r_ana.status_code == 200
    assert r_ana.json()["kpis"]["total_addresses"] == 1

    r_eval = test_client.get("/api/evaluation/run?run_geocoding=false")
    assert r_eval.status_code == 200
    assert r_eval.json()["dataset_size"] == 16
