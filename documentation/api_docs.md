# LandmarkLocate REST API Documentation

Base URL (local dev): `http://127.0.0.1:8000`

All validation and upstream errors return a consistent JSON envelope:
```json
{
  "error": {
    "code": "VALIDATION_ERROR | UPSTREAM_RATE_LIMIT | UPSTREAM_TIMEOUT | NOT_FOUND",
    "message": "Human-readable error description",
    "details": {}
  }
}
```

## Endpoints

### `GET /api/health`
Returns database connectivity, stored address count, active spaCy pipeline mode, and heuristic confidence weights.

### `POST /api/analyze`
Runs the full pipeline: cleaning -> parsing -> Nominatim geocoding -> Overpass landmark matching -> ranking -> confidence scoring -> optional OSRM routing -> SQLite persistence.
```json
{
  "address": "No 7B, Kamarajar Rd, near Periyar Bus Stand, Madurai 625001",
  "customer_name": "Meenakshi Sundaram",
  "customer_phone": "+91 9876543210",
  "save_to_db": true,
  "is_sample": false,
  "include_route": true
}
```

### `POST /api/parse`
Offline cleaning, component parsing, and landmark extraction (no external OSM API calls).

### `POST /api/landmarks/match`
Queries OpenStreetMap Overpass around `(center_lat, center_lng)` for extracted landmarks or a single `landmark_name`.

### `POST /api/geocode`
Direct Nominatim geocoding endpoint with rate limiting and SQLite caching.

### `GET /api/route?dest_lat=...&dest_lng=...`
Optional OSRM driving route from the configured delivery hub (`DEFAULT_HUB_LAT`, `DEFAULT_HUB_LNG`), with graceful fallback metadata when OSRM is unavailable.

### `GET /api/addresses`
Paginated, searchable, filterable, and sortable list of stored addresses (`search`, `status`, `confidence_label`, `sort_by`, `sort_dir`, `page`, `page_size`).

### `GET /api/addresses/{id}`
Full record including parsed components, matched landmarks, ranked candidates, and separate verification history.

### `DELETE /api/addresses/{id}`
Deletes an address record and cascades to its child tables.

### `POST /api/addresses/{id}/reanalyze`
Re-runs the full pipeline on the stored original address.

### `POST /api/verify/{id}`
Records customer/operator verification (`confirm`, `correct_location`, `add_details`, `reject`) in `verification_records` without mutating `original_address`.

### `GET /api/analytics/summary`
Aggregated KPIs, confidence distribution, landmark type frequency, daily volume, and verification outcomes (supports `start_date` and `end_date`).

### `GET /api/analytics/export`
Streams stored address records as CSV.

### `GET /api/evaluation/run?run_geocoding=false&limit=16`
Evaluates `dataset/test_addresses.csv` for component precision/recall/F1 and optionally live OSM geocoding distance error.
