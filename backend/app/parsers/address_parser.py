"""Structured Indian / Tamil Nadu address parser combining spaCy, regex, and gazetteer rules."""

import re
from typing import Dict, List, Optional, Tuple

from app.models.schemas import ComponentDetail, ParsedComponents
from app.parsers.landmark_extractor import (
    RELATION_PATTERN,
    classify_landmark_type,
    extract_landmarks,
    get_spacy_nlp,
)
from app.parsers.tn_gazetteer import (
    CANONICAL_CITY_NAMES,
    TN_CITY_TO_DISTRICT,
    TN_DISTRICTS,
    TN_KNOWN_AREAS,
)


HOUSE_NO_PATTERNS = [
    re.compile(
        r"\b(?:Door\s+No\.?|D\.?\s*No\.?|Plot\s+No\.?|Flat\s+No\.?|House\s+No\.?|H\.?\s*No\.?|No\.?)\s*[:\-]?\s*([A-Za-z0-9/\-]+(?:\s*[A-Za-z])?)\b",
        re.IGNORECASE,
    ),
    re.compile(r"^\s*(\d{1,4}[A-Za-z]?(?:/\d{1,4}[A-Za-z]?)?(?:\-\d{1,3}[A-Za-z]?)?)\b"),
]

STREET_KEYWORDS = (
    r"(?:Road|Street|Lane|Cross|Main\s+Road|Main|Bypass\s+Road|Highway|Salai|Avenue|Boulevard|Path|Layout)"
)
AREA_KEYWORDS = (
    r"(?:Nagar|Colony|Puram|Pakkam|Palayam|Patti|Kudi|Extension|Extn|Phase|Sector|Block|Enclave|Gardens|Town|Pet|Pettai)"
)


def _strip_landmark_phrases(clause: str) -> str:
    return re.sub(
        rf"\b(?:{RELATION_PATTERN})\b.*$",
        "",
        clause,
        flags=re.IGNORECASE,
    ).strip(" ,.-")


def _extract_pin(text: str) -> Tuple[Optional[str], str]:
    """Extract 6-digit Indian PIN code and assess validity."""
    # Prefer 6-digit PINs starting with 1-8 (6xx for Tamil Nadu/Kerala/Puducherry)
    matches = re.findall(r"\b([1-8]\d{5})\b", text)
    if not matches:
        # Check for malformed 5- or 7-digit near PIN keyword
        if re.search(r"\bPIN\s*[:\-]?\s*\d{4,8}\b", text, re.IGNORECASE):
            return None, "ambiguous"
        return None, "missing"
    if len(set(matches)) > 1:
        return matches[0], "ambiguous"
    return matches[0], "found"


def _extract_state(text: str) -> Tuple[Optional[str], str]:
    if re.search(r"\bTamil\s*Nadu\b", text, re.IGNORECASE):
        return "Tamil Nadu", "found"
    if re.search(r"\bPuducherry\b|\bPondicherry\b", text, re.IGNORECASE):
        return "Puducherry", "found"
    return None, "missing"


def _extract_city_and_district(
    clauses: List[str], full_text: str
) -> Tuple[ComponentDetail, ComponentDetail]:
    found_cities: List[str] = []
    found_districts: List[str] = []

    low_full = full_text.lower()

    # Explicit "X District" pattern
    dist_match = re.search(r"\b([A-Za-z]+)\s+District\b", full_text, re.IGNORECASE)
    if dist_match:
        cand = dist_match.group(1).strip().title()
        if cand in TN_DISTRICTS:
            found_districts.append(cand)

    # Search clauses from right to left for city / district matches
    for clause in reversed(clauses):
        clean_c = re.sub(r"\b6\d{5}\b", "", clause).strip(" ,.-")
        clean_c = re.sub(r"\bTamil\s+Nadu\b", "", clean_c, flags=re.IGNORECASE).strip(" ,.-")
        clean_c = re.sub(r"\bDistrict\b", "", clean_c, flags=re.IGNORECASE).strip(" ,.-")
        if not clean_c:
            continue
        low_c = clean_c.lower()

        # Exact clause match or word boundary match against TN cities
        for city_key, district_val in TN_CITY_TO_DISTRICT.items():
            if re.search(rf"\b{re.escape(city_key)}\b", low_c):
                # Avoid matching when the city word is strictly part of a street/landmark name like "Madurai Road"
                if re.search(rf"\b{re.escape(city_key)}\s+(?:Road|Street|Main|Bus|Station|Temple|Nagar|Colony)\b", low_c):
                    continue
                canonical_city = CANONICAL_CITY_NAMES.get(city_key, city_key.title())
                if canonical_city not in found_cities:
                    found_cities.append(canonical_city)
                if district_val not in found_districts:
                    found_districts.append(district_val)

        # Also check explicit district name alone
        for dist in TN_DISTRICTS:
            if re.search(rf"\b{re.escape(dist.lower())}\b", low_c):
                if re.search(rf"\b{re.escape(dist.lower())}\s+(?:Road|Street|Main|Bus|Station|Temple|Nagar|Colony)\b", low_c):
                    continue
                if dist not in found_districts:
                    found_districts.append(dist)

    city_detail = ComponentDetail(value=None, status="missing")
    if len(found_cities) == 1:
        city_detail = ComponentDetail(value=found_cities[0], status="found")
    elif len(found_cities) > 1:
        city_detail = ComponentDetail(value=found_cities[0], status="ambiguous")

    district_detail = ComponentDetail(value=None, status="missing")
    if len(found_districts) == 1:
        district_detail = ComponentDetail(value=found_districts[0], status="found")
    elif len(found_districts) > 1:
        district_detail = ComponentDetail(value=found_districts[0], status="ambiguous")

    # If state wasn't mentioned but a TN city was found, keep state missing (honest!)
    # or check if India/TN inferred only in geocoding query, NOT falsely marked as 'found' in raw parse.
    _ = low_full
    return city_detail, district_detail


def parse_address(cleaned_text: str) -> ParsedComponents:
    """
    Parse a cleaned Indian/Tamil Nadu address into structured components
    and landmarks with explicit found/missing/ambiguous status flags.
    """
    _nlp, _mode = get_spacy_nlp()

    # 1. Landmarks + spaCy tokens
    landmarks, tokens_meta = extract_landmarks(cleaned_text)

    # 2. PIN & State
    pin_val, pin_status = _extract_pin(cleaned_text)
    state_val, state_status = _extract_state(cleaned_text)

    # 3. Clauses
    clauses = [c.strip() for c in re.split(r"[,;/]+", cleaned_text) if c.strip()]

    # 4. City & District
    city_detail, district_detail = _extract_city_and_district(clauses, cleaned_text)

    # 5. House / Door No.
    house_val: Optional[str] = None
    house_status = "missing"
    for pat in HOUSE_NO_PATTERNS:
        m = pat.search(cleaned_text)
        if m:
            candidate = m.group(1).strip(" ,.")
            # Guard against matching PIN code as house number
            if not re.fullmatch(r"\d{6}", candidate):
                house_val = candidate
                house_status = "found"
                break

    # 6. Street & Area
    street_val: Optional[str] = None
    street_status = "missing"
    area_val: Optional[str] = None
    area_status = "missing"

    landmark_raw_set = {lm.raw_text.lower() for lm in landmarks}

    for clause in clauses:
        # Remove house number prefix if present at start of clause
        c_no_house = re.sub(
            r"^(?:Door\s+No\.?|D\.?\s*No\.?|Plot\s+No\.?|Flat\s+No\.?|House\s+No\.?|H\.?\s*No\.?|No\.?)\s*[:\-]?\s*[A-Za-z0-9/\-]+(?:\s*[A-Za-z])?\s*,?\s*",
            "",
            clause,
            flags=re.IGNORECASE,
        ).strip(" ,.-")
        # Only strip bare leading number when it's not part of a numbered street like "100 Feet Road" or "2nd Cross"
        if not re.match(r"^\d+\s+(?:Feet|Ft|Cross|Main|Lane|Block|Sector|Phase|Street|Road)\b", c_no_house, re.IGNORECASE):
            c_no_house = re.sub(r"^\d{1,4}[A-Za-z]?(?:/\d{1,4}[A-Za-z]?)?\s+", "", c_no_house).strip(" ,.-")

        # Strip landmark tail if attached
        c_core = _strip_landmark_phrases(c_no_house)
        if not c_core:
            continue

        # Skip if this clause is just PIN / state / city / district
        c_check = re.sub(r"\b6\d{5}\b", "", c_core).strip(" ,.-")
        c_check = re.sub(r"\bTamil\s+Nadu\b", "", c_check, flags=re.IGNORECASE).strip(" ,.-")
        if not c_check:
            continue
        if city_detail.value and c_check.lower() == city_detail.value.lower():
            continue
        if district_detail.value and c_check.lower() in {
            district_detail.value.lower(),
            f"{district_detail.value.lower()} district",
        }:
            continue
        if c_check.lower() in landmark_raw_set or (
            classify_landmark_type(c_check) != "other"
            and not re.search(STREET_KEYWORDS, c_check, re.IGNORECASE)
            and not re.search(AREA_KEYWORDS, c_check, re.IGNORECASE)
        ):
            continue

        # Known area check
        if c_check.lower() in TN_KNOWN_AREAS and not area_val:
            area_val = c_check
            area_status = "found"
            continue

        # Street check
        if re.search(rf"\b{STREET_KEYWORDS}\b", c_check, re.IGNORECASE) and not street_val:
            street_val = c_check
            street_status = "found"
            continue

        # Area suffix check
        if re.search(rf"\b{AREA_KEYWORDS}\b", c_check, re.IGNORECASE) and not area_val:
            area_val = c_check
            area_status = "found"
            continue

    # Second pass: fallback unassigned non-landmark intermediate clause as area if area still missing
    if not area_val:
        for clause in clauses:
            c_clean = _strip_landmark_phrases(clause)
            c_clean = re.sub(r"^(?:Door\s+No\.?|No\.?)\s*[A-Za-z0-9/\-]+\s*", "", c_clean, flags=re.IGNORECASE).strip(" ,.-")
            c_clean = re.sub(r"\b6\d{5}\b|\bTamil\s+Nadu\b|\bDistrict\b", "", c_clean, flags=re.IGNORECASE).strip(" ,.-")
            if not c_clean or len(c_clean) < 3:
                continue
            if c_clean == street_val:
                continue
            if city_detail.value and c_clean.lower() == city_detail.value.lower():
                continue
            if district_detail.value and c_clean.lower() == district_detail.value.lower():
                continue
            if house_val and c_clean == house_val:
                continue
            if classify_landmark_type(c_clean) != "other":
                continue
            # Likely a locality/village/area
            if re.match(r"^[A-Za-z\s.\-]{3,40}$", c_clean):
                area_val = c_clean
                area_status = "found"
                break

    # Assemble clean normalized address string from found parts
    formatted_parts = [
        p
        for p in [
            f"No. {house_val}" if house_val else None,
            street_val,
            area_val,
            city_detail.value,
            district_detail.value if district_detail.value and district_detail.value != city_detail.value else None,
            state_val or ("Tamil Nadu" if city_detail.value or (pin_val and pin_val.startswith("6")) else None),
            pin_val,
        ]
        if p
    ]
    formatted_address = ", ".join(formatted_parts) if formatted_parts else cleaned_text

    return ParsedComponents(
        house_no=ComponentDetail(value=house_val, status=house_status),  # type: ignore[arg-type]
        street=ComponentDetail(value=street_val, status=street_status),  # type: ignore[arg-type]
        area=ComponentDetail(value=area_val, status=area_status),  # type: ignore[arg-type]
        city=city_detail,
        district=district_detail,
        state=ComponentDetail(value=state_val, status=state_status),  # type: ignore[arg-type]
        pin=ComponentDetail(value=pin_val, status=pin_status),  # type: ignore[arg-type]
        landmarks=landmarks,
        formatted_address=formatted_address,
        tokens=tokens_meta,
    )
