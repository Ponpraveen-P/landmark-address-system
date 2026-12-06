# LandmarkLocate System Architecture

## Overview
LandmarkLocate is a landmark-aware address parsing, OpenStreetMap geocoding, and verification system built for unstructured Indian delivery addresses (with a focus on Tamil Nadu).

## Pipeline Flow
1. **Text Cleaning & Normalization (`app/parsers/text_cleaner.py`)**
   - Normalizes whitespace, commas, and Indian abbreviations (`opp`, `nr`, `b/h`, `Rd`, `St`, `D.No`, `TN`).
   - Normalizes Tamil transliterations and common misspellings (`kovil` -> `Temple`, `salai` -> `Road`, `theru` -> `Street`, `bustand` -> `Bus Stand`, `Virudhunagr` -> `Virudhunagar`, plus `rapidfuzz` city matching).
   - Emits `diff_items` so the UI highlights every transformation.

2. **NLP Parsing & Landmark Extraction (`app/parsers/address_parser.py`, `landmark_extractor.py`)**
   - Uses `spaCy` (`en_core_web_sm` with `EntityRuler`, falling back to `spacy.blank("en")` + `EntityRuler` if model isn't installed) plus regex and a Tamil Nadu gazetteer (`tn_gazetteer.py`).
   - Extracts `house_no`, `street`, `area`, `city`, `district`, `state`, `pin` (6-digit regex), each tagged `found | missing | ambiguous`.
   - Extracts landmark phrases with spatial relations (`near`, `opposite`, `behind`, `beside`) and classifies them (`bus_stand`, `temple`, `hospital`, `school`, `bank`, `railway_station`, `market`, `police_station`, `petrol_bunk`, `government`, `other`).

3. **Geocoding (`app/services/nominatim_service.py`)**
   - Runs structured (`street`, `city`, `state`, `postalcode`) and free-text (`area + city`, `landmark + city`) queries against OpenStreetMap Nominatim.
   - Enforces Nominatim usage policy: custom `User-Agent`, async 1.1s rate limiter, and persistent SQLite caching (`geocode_cache`).

4. **Overpass Landmark Matching (`app/services/overpass_service.py`)**
   - Queries OpenStreetMap Overpass API within 4,000 m around the initial candidate (or TN city anchor) using tag filters mapped from `landmark_type`.
   - Ranks OSM POIs using `rapidfuzz.fuzz.token_set_ratio` and Haversine distance, caching results in `overpass_cache`.

5. **Candidate Ranking & Heuristic Confidence Scoring (`candidate_ranker.py`, `confidence_scorer.py`)**
   - Ranks Nominatim candidates by landmark proximity (0-45), city/district/PIN agreement (0-30), and OSM `place_rank` granularity (0-25).
   - Computes an **uncalibrated heuristic score (0-100)** from configurable weights in `.env`:
     - Component completeness: 35
     - Landmark OSM match & proximity: 25
     - Geographic & PIN consistency: 20
     - Geocoding granularity: 20
   - Generates transparent warnings (PIN/city mismatch, approximate-only result, unmatched landmarks) and follow-up verification questions.

6. **Database Storage (`database/schema.sql`)**
   - SQLite-first (MySQL-ready DDL) with separate `addresses` and `verification_records` tables so original customer input is never overwritten by manual verification or pin corrections.
