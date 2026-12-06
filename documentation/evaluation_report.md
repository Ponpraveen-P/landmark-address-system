# LandmarkLocate Evaluation Report

## 1. Test Dataset
Evaluated against `dataset/test_addresses.csv` (16 labelled Tamil Nadu addresses covering complete, incomplete, multi-landmark, misspelled, wrong-PIN, ambiguous landmark, transliteration, and missing city/district cases across Madurai, Chennai, Coimbatore, Virudhunagar, Sivakasi, Tiruchirappalli, Salem, Tirunelveli, Erode, and Thanjavur).

## 2. Offline NLP Component Extraction (16 Cases)
- **Micro Precision:** `0.952`
- **Micro Recall:** `0.920`
- **Micro F1:** `0.936`
- **Landmark Extraction Accuracy:** `1.000` (100%)

| Component | Precision | Recall | F1 |
| --- | ---: | ---: | ---: |
| `house_no` | 1.000 | 0.929 | 0.963 |
| `street` | 0.900 | 0.750 | 0.818 |
| `area` | 0.875 | 1.000 | 0.933 |
| `city` | 0.933 | 0.933 | 0.933 |
| `district` | 1.000 | 1.000 | 1.000 |
| `state` | 1.000 | 0.800 | 0.889 |
| `pin` | 0.933 | 1.000 | 0.966 |

## 3. Live OpenStreetMap Nominatim Subset Evaluation (First 6 Cases)
- **Geocoding Success Rate:** `1.000` (6/6 returned valid coordinates)
- **Mean Distance Error:** `1191.5 m`
- **Median Distance Error:** `771.5 m`
- **Flagged for Manual Verification (Score < 60):** `33.3%`

## 4. End-to-End HTTP Verification (`POST /api/analyze`)
Tested against live FastAPI (`uvicorn`), OpenStreetMap Nominatim, and Overpass API on:
`"No 7B, Kamarajar Road, Near Periyar Bus Stand, Behind Meenakshi Temple, Madurai 625001"`
- Confidence: `82` (`High` heuristic score, uncalibrated)
- Selected coordinate: `(9.9159507, 78.111777)`
- Overpass landmark matches:
  - `Meenakshi Temple` -> `Meenakshi Amman Temple` (matched)
  - `Periyar Bus Stand` -> `Ponmeni Bus stop` (closest matching bus-stop tag returned within 4 km; highlights OSM tagging variability for local bus stands)

## 5. Known Limitations Observed
1. **OSM Landmark Coverage & Tagging:** Rural landmarks or specific local transit stands may either be missing in Overpass or tagged under alternate names/amenity types, causing occasional generic-type fallback matches.
2. **Public Overpass Rate/Load:** The primary `overpass-api.de` endpoint intermittently returns HTTP 502 or times out under load; LandmarkLocate includes a fallback mirror (`maps.mail.ru`) and gracefully degrades without failing the request.
3. **Granularity:** OpenStreetMap Nominatim in Indian cities usually resolves to street or locality level rather than individual house door numbers; uncertainty radii and disclaimers communicate this explicitly.
4. **Heuristic Confidence Score:** The 0–100 score is a weighted rule-based heuristic, not a calibrated probability.
