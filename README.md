# LandmarkLocate — Landmark-Aware Address Parsing & Geocoding System

A full-stack local web application for parsing unstructured Indian (especially Tamil Nadu) delivery addresses, matching local landmarks against OpenStreetMap (Overpass API), geocoding with Nominatim, scoring confidence transparently, visualizing uncertainty on an interactive Leaflet map, and capturing customer verification separately from original address inputs.

> **Honesty & Accuracy Notice:** Coordinates are OpenStreetMap estimates, not guaranteed house-level locations. Confidence scores (0–100) are documented, uncalibrated heuristics designed to flag ambiguous or incomplete addresses for human confirmation.

---

## Folder Structure

```text
landmark-address-system/
  frontend/       # React + Vite + Tailwind CSS + Leaflet + Recharts
  backend/        # FastAPI + spaCy + rapidfuzz + httpx + SQLite
  dataset/        # Labelled Tamil Nadu test dataset & evaluation script
  database/       # SQLite-first, MySQL-ready schema.sql
  documentation/  # Architecture, API docs, and evaluation report
  README.md
```

---

## Prerequisites (Windows)

- **Python 3.11 – 3.13**
- **Node.js 18+** and **npm**
- Internet access for live OpenStreetMap Nominatim, Overpass API, map tiles, and optional OSRM routing

---

## Setup & Run Instructions (Windows PowerShell)

### 1. Backend Setup

```powershell
cd landmark-address-system\backend

# Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install Python dependencies
pip install -r requirements.txt

# Download spaCy English model
python -m spacy download en_core_web_sm

# Configure environment variables
Copy-Item .env.example .env
```

Edit `backend\.env` and set a descriptive `NOMINATIM_USER_AGENT` with your project/contact email per OpenStreetMap's Nominatim Usage Policy.

Start the FastAPI server:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API docs will be available at `http://127.0.0.1:8000/docs`.

### 2. Frontend Setup

Open a second PowerShell terminal:

```powershell
cd landmark-address-system\frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. Vite proxies `/api/*` requests directly to `http://127.0.0.1:8000`.

---

## Running Tests & Evaluation

### Unit & API Tests

```powershell
cd landmark-address-system\backend
.\.venv\Scripts\pytest -v
```

### Dataset Evaluation

Offline NLP/component extraction evaluation on `dataset/test_addresses.csv`:

```powershell
cd landmark-address-system
.\backend\.venv\Scripts\python.exe dataset\evaluate.py
```

Live OSM geocoding + Overpass landmark evaluation (respects 1 req/sec Nominatim rate limit):

```powershell
.\backend\.venv\Scripts\python.exe dataset\evaluate.py --live --limit 6
```

---

## Known Limitations

- Rural or newly named local landmarks (e.g., small temples or informal street stalls) may not exist in OpenStreetMap; LandmarkLocate marks them honestly as **Unmatched in OSM** and lowers confidence rather than fabricating coordinates.
- Nominatim in India typically resolves down to street or neighbourhood/locality level rather than individual door numbers; uncertainty circles reflect this granularity.
- OSRM public demo routing may occasionally time out; the map gracefully falls back to displaying the hub marker and straight-line reference.
