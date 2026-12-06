-- LandmarkLocate Database Schema (SQLite-first, MySQL-ready)
-- Note: For MySQL, replace AUTOINCREMENT with AUTO_INCREMENT and TEXT timestamps with DATETIME/TIMESTAMP.

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    phone TEXT,
    email TEXT,
    role TEXT NOT NULL DEFAULT 'customer', -- customer | operator | admin
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS addresses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    customer_name TEXT,
    customer_phone TEXT,
    original_address TEXT NOT NULL,
    cleaned_address TEXT NOT NULL,
    parsed_address TEXT, -- formatted normalized string assembled from components
    lat REAL,
    lng REAL,
    confidence_score INTEGER NOT NULL DEFAULT 0, -- 0-100 heuristic score (uncalibrated)
    confidence_label TEXT NOT NULL DEFAULT 'Low', -- High | Medium | Low
    confidence_breakdown_json TEXT, -- JSON explaining factor contributions
    warnings_json TEXT, -- JSON array of warning messages
    provider TEXT NOT NULL DEFAULT 'nominatim', -- nominatim | nominatim+overpass | manual
    verification_status TEXT NOT NULL DEFAULT 'Pending', -- Pending | Confirmed | Corrected | Rejected
    uncertainty_radius_m INTEGER,
    is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS parsed_address_components (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    address_id INTEGER NOT NULL,
    house_no TEXT,
    house_no_status TEXT NOT NULL DEFAULT 'missing', -- found | missing | ambiguous
    street TEXT,
    street_status TEXT NOT NULL DEFAULT 'missing',
    area TEXT,
    area_status TEXT NOT NULL DEFAULT 'missing',
    city TEXT,
    city_status TEXT NOT NULL DEFAULT 'missing',
    district TEXT,
    district_status TEXT NOT NULL DEFAULT 'missing',
    state TEXT,
    state_status TEXT NOT NULL DEFAULT 'missing',
    pin TEXT,
    pin_status TEXT NOT NULL DEFAULT 'missing',
    landmarks_json TEXT, -- JSON array of extracted landmark strings & relations
    raw_tokens_json TEXT, -- JSON array of spaCy / regex extraction metadata
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (address_id) REFERENCES addresses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS landmarks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    address_id INTEGER NOT NULL,
    raw_text TEXT NOT NULL,
    relation TEXT, -- near | opposite | behind | beside | next_to | inside | via
    landmark_name TEXT NOT NULL,
    landmark_type TEXT NOT NULL DEFAULT 'other', -- bus_stand | school | hospital | bank | temple | railway_station | market | other
    osm_matched INTEGER NOT NULL DEFAULT 0, -- 1 if matched in OSM/Overpass, 0 otherwise
    osm_id TEXT,
    osm_name TEXT,
    osm_tags_json TEXT,
    lat REAL,
    lng REAL,
    distance_to_candidate_m REAL,
    match_score REAL DEFAULT 0.0,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (address_id) REFERENCES addresses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS geocoding_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    address_id INTEGER NOT NULL,
    rank_order INTEGER NOT NULL DEFAULT 1,
    is_selected INTEGER NOT NULL DEFAULT 0,
    provider TEXT NOT NULL DEFAULT 'nominatim',
    query_used TEXT NOT NULL,
    display_name TEXT NOT NULL,
    lat REAL NOT NULL,
    lng REAL NOT NULL,
    osm_type TEXT,
    osm_id TEXT,
    place_rank INTEGER,
    address_type TEXT,
    importance REAL,
    boundingbox_json TEXT,
    candidate_score INTEGER NOT NULL DEFAULT 0,
    distance_to_landmarks_m REAL,
    score_reason TEXT,
    raw_response_json TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (address_id) REFERENCES addresses(id) ON DELETE CASCADE
);

-- Stores verified/corrected addresses SEPARATELY from original addresses
CREATE TABLE IF NOT EXISTS verification_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    address_id INTEGER NOT NULL,
    original_address TEXT NOT NULL,
    verified_address TEXT NOT NULL,
    verified_components_json TEXT,
    verified_lat REAL,
    verified_lng REAL,
    status TEXT NOT NULL DEFAULT 'Pending', -- Pending | Confirmed | Corrected | Rejected
    action_taken TEXT NOT NULL, -- confirm | correct_location | add_details
    selected_candidate_id INTEGER,
    followup_answers_json TEXT,
    notes TEXT,
    verified_by TEXT DEFAULT 'customer',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (address_id) REFERENCES addresses(id) ON DELETE CASCADE
);

-- Persistent cache for Nominatim geocoding queries (respects OSM usage policy)
CREATE TABLE IF NOT EXISTS geocode_cache (
    query_hash TEXT PRIMARY KEY,
    query_text TEXT NOT NULL,
    provider TEXT NOT NULL DEFAULT 'nominatim',
    response_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

-- Persistent cache for Overpass API landmark lookups
CREATE TABLE IF NOT EXISTS overpass_cache (
    query_hash TEXT PRIMARY KEY,
    landmark_name TEXT NOT NULL,
    landmark_type TEXT,
    center_lat REAL,
    center_lng REAL,
    radius_m INTEGER,
    response_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_addresses_created_at ON addresses(created_at);
CREATE INDEX IF NOT EXISTS idx_addresses_status ON addresses(verification_status);
CREATE INDEX IF NOT EXISTS idx_addresses_confidence ON addresses(confidence_score);
CREATE INDEX IF NOT EXISTS idx_landmarks_address_id ON landmarks(address_id);
CREATE INDEX IF NOT EXISTS idx_geocoding_address_id ON geocoding_results(address_id);
CREATE INDEX IF NOT EXISTS idx_verification_address_id ON verification_records(address_id);
