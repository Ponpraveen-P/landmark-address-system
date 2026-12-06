"""spaCy EntityRuler + regex landmark extraction and type classification."""

import re
from functools import lru_cache
from typing import Dict, List, Optional, Tuple

import spacy
from spacy.language import Language

from app.models.schemas import ExtractedLandmark


LANDMARK_TYPE_KEYWORDS: Dict[str, List[str]] = {
    "bus_stand": ["bus stand", "bus stop", "bus terminus", "bus depot", "mofussil bus stand"],
    "temple": ["temple", "kovil", "koil", "amman temple", "murugan temple", "vinayagar temple", "church", "mosque", "masjid"],
    "hospital": ["hospital", "clinic", "medical", "nursing home", "phc", "medical college"],
    "school": ["school", "higher secondary", "matriculation", "vidyalaya", "college", "polytechnic", "university"],
    "bank": ["bank", "sbi", "hdfc", "icici", "indian bank", "canara bank", "iob", "axis bank", "atm"],
    "railway_station": ["railway station", "railway jn", "junction", "rail station", "metro station"],
    "market": ["market", "bazaar", "sandhai", "shopping complex", "mall"],
    "police_station": ["police station", "police outpost"],
    "petrol_bunk": ["petrol bunk", "petrol pump", "fuel station", "indian oil", "hp petrol", "bharat petroleum"],
    "government": ["collectorate", "taluk office", "municipal office", "corporation office", "post office", "court"],
}

RELATION_PATTERN = (
    r"(?:near|opposite(?:\s+to)?|opp(?:\s+to)?|behind|backside(?:\s+of)?|"
    r"beside|next\s+to|adjacent\s+to|in\s+front\s+of|close\s+to|facing|around)"
)


@lru_cache(maxsize=1)
def get_spacy_nlp() -> Tuple[Language, str]:
    """
    Load spaCy model ('en_core_web_sm' if installed, else spaCy blank 'en')
    and attach an EntityRuler for Indian landmarks, relations, and PIN codes.
    """
    mode = "spacy_blank_entity_ruler"
    try:
        nlp = spacy.load("en_core_web_sm")
        mode = "spacy_en_core_web_sm_entity_ruler"
    except OSError:
        nlp = spacy.blank("en")

    if "entity_ruler" not in nlp.pipe_names:
        ruler = nlp.add_pipe("entity_ruler", before="ner" if "ner" in nlp.pipe_names else None)
    else:
        ruler = nlp.get_pipe("entity_ruler")

    patterns = [
        {"label": "PIN_CODE", "pattern": [{"TEXT": {"REGEX": r"^6\d{5}$"}}]},
        {"label": "LANDMARK_REL", "pattern": [{"LOWER": {"IN": ["near", "opposite", "behind", "beside", "facing"]}}]},
        {"label": "LANDMARK_REL", "pattern": [{"LOWER": "next"}, {"LOWER": "to"}]},
        {"label": "LANDMARK_REL", "pattern": [{"LOWER": "adjacent"}, {"LOWER": "to"}]},
        {"label": "LANDMARK_REL", "pattern": [{"LOWER": "in"}, {"LOWER": "front"}, {"LOWER": "of"}]},
        {"label": "LANDMARK_TYPE", "pattern": [{"LOWER": "bus"}, {"LOWER": {"IN": ["stand", "stop", "terminus"]}}]},
        {"label": "LANDMARK_TYPE", "pattern": [{"LOWER": "railway"}, {"LOWER": {"IN": ["station", "junction"]}}]},
        {"label": "LANDMARK_TYPE", "pattern": [{"LOWER": {"IN": ["temple", "hospital", "school", "college", "bank", "church", "mosque", "market"]}}]},
        {"label": "LANDMARK_TYPE", "pattern": [{"LOWER": "police"}, {"LOWER": "station"}]},
        {"label": "LANDMARK_TYPE", "pattern": [{"LOWER": "petrol"}, {"LOWER": {"IN": ["bunk", "pump"]}}]},
        {"label": "STATE", "pattern": [{"LOWER": "tamil"}, {"LOWER": "nadu"}]},
    ]
    ruler.add_patterns(patterns)
    return nlp, mode


def classify_landmark_type(text: str) -> str:
    low = text.lower()
    for ltype, keywords in LANDMARK_TYPE_KEYWORDS.items():
        for kw in keywords:
            if kw in low:
                return ltype
    return "other"


def _normalize_relation(rel: Optional[str]) -> Optional[str]:
    if not rel:
        return None
    r = rel.strip().lower()
    if r.startswith("opp"):
        return "opposite"
    if r.startswith("backside") or r == "behind":
        return "behind"
    if r in {"next to", "adjacent to", "beside"}:
        return "beside"
    if r in {"in front of", "facing"}:
        return "opposite"
    return "near"


def _clean_landmark_name(name: str) -> str:
    # Stop if city/state/pin accidentally leaked at the tail
    cleaned = re.sub(r"\b6\d{5}\b", "", name)
    cleaned = re.sub(r"\bTamil\s+Nadu\b", "", cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.strip(" ,.;:-")
    return cleaned


def extract_landmarks(cleaned_text: str) -> Tuple[List[ExtractedLandmark], List[Dict[str, str]]]:
    """
    Extract landmark phrases with spatial relations and types using
    spaCy EntityRuler tokens + structured relation regexes.
    """
    nlp, _mode = get_spacy_nlp()
    doc = nlp(cleaned_text)
    tokens_meta = [
        {"text": ent.text, "label": ent.label_, "start": ent.start_char, "end": ent.end_char}
        for ent in doc.ents
    ]

    extracted: List[ExtractedLandmark] = []
    seen_names = set()

    # 1. Clause-by-clause scan for explicit spatial relations: "near X", "opposite Y", "behind Z"
    clauses = [c.strip() for c in re.split(r"[,;/]+", cleaned_text) if c.strip()]
    rel_regex = re.compile(
        rf"\b({RELATION_PATTERN})\s+([A-Za-z0-9&'.\-\s]{{3,70}}?)(?=(?:\b(?:{RELATION_PATTERN})\b|$))",
        flags=re.IGNORECASE,
    )

    for clause in clauses:
        matches = list(rel_regex.finditer(clause))
        if matches:
            for m in matches:
                rel_raw = m.group(1)
                name_raw = _clean_landmark_name(m.group(2))
                # Trim trailing generic address words if they belong to a different clause
                name_raw = re.sub(r"\b(?:District|Dist)\b.*$", "", name_raw, flags=re.IGNORECASE).strip(" ,")
                if len(name_raw) < 3:
                    continue
                ltype = classify_landmark_type(name_raw)
                norm_key = name_raw.lower()
                if norm_key not in seen_names:
                    seen_names.add(norm_key)
                    extracted.append(
                        ExtractedLandmark(
                            raw_text=m.group(0).strip(),
                            relation=_normalize_relation(rel_raw),
                            landmark_name=name_raw,
                            landmark_type=ltype,
                        )
                    )
        else:
            # 2. Implicit landmark clause (e.g., "Sri Murugan Temple" or "SBI Bank" without preposition)
            ltype = classify_landmark_type(clause)
            if ltype != "other" and not re.search(r"\b(?:No\.|Door\s+No\.|Flat|Plot)\b", clause, re.IGNORECASE):
                name_clean = _clean_landmark_name(clause)
                if len(name_clean) >= 3 and name_clean.lower() not in seen_names:
                    seen_names.add(name_clean.lower())
                    extracted.append(
                        ExtractedLandmark(
                            raw_text=clause,
                            relation="near",
                            landmark_name=name_clean,
                            landmark_type=ltype,
                        )
                    )

    return extracted, tokens_meta
