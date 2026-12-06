"""Text cleaning and normalization for unstructured Indian & Tamil Nadu addresses."""

import re
from typing import List, Tuple

from rapidfuzz import fuzz, process

from app.models.schemas import CleaningDiffItem, CleaningResult
from app.parsers.tn_gazetteer import (
    ABBREVIATION_EXPANSIONS,
    SPELLING_AND_TRANSLITERATION_MAP,
    TN_CITY_TO_DISTRICT,
)


def _apply_fuzzy_city_fix(tokens: List[str], diff_items: List[CleaningDiffItem]) -> List[str]:
    """Fix minor misspellings of Tamil Nadu city names using high-threshold fuzzy match."""
    city_candidates = [c.title() for c in TN_CITY_TO_DISTRICT.keys()]
    updated: List[str] = []
    skip_words = {
        "road", "street", "nagar", "colony", "temple", "hospital", "school",
        "station", "stand", "market", "tamil", "nadu", "india", "near",
        "opposite", "behind", "beside", "district", "block", "phase", "sector",
        "avenue", "cross", "main", "east", "west", "north", "south", "door",
        "flat", "floor", "plot", "apartment", "apartments", "building", "bank",
    }
    for tok in tokens:
        stripped = tok.strip(".,;:-")
        low = stripped.lower()
        if (
            len(stripped) >= 6
            and stripped.isalpha()
            and low not in TN_CITY_TO_DISTRICT
            and low not in skip_words
        ):
            match = process.extractOne(
                stripped.title(),
                city_candidates,
                scorer=fuzz.ratio,
                score_cutoff=86,
            )
            if match:
                canonical, _score, _ = match
                if canonical.lower() != low:
                    diff_items.append(
                        CleaningDiffItem(
                            original=stripped,
                            normalized=canonical,
                            reason=f"Corrected city spelling '{stripped}' -> '{canonical}'",
                        )
                    )
                    updated.append(tok.replace(stripped, canonical))
                    continue
        updated.append(tok)
    return updated


def clean_address(raw_text: str) -> CleaningResult:
    """
    Normalize whitespace, punctuation, Indian address abbreviations,
    Tamil transliteration variants, and common misspellings.
    """
    original = raw_text.strip()
    text = original
    diff_items: List[CleaningDiffItem] = []

    # Collapse weird unicode spaces/tabs/newlines into clean comma-separated segments
    text_ws = re.sub(r"[\r\n]+", ", ", text)
    text_ws = re.sub(r"[ \t]+", " ", text_ws)
    text_ws = re.sub(r"\s*,\s*", ", ", text_ws)
    text_ws = re.sub(r",{2,}", ",", text_ws).strip(" ,")
    if text_ws != original:
        diff_items.append(
            CleaningDiffItem(
                original=original,
                normalized=text_ws,
                reason="Normalized line breaks, commas, and extra whitespace",
            )
        )
    text = text_ws

    # Expand abbreviations
    for pattern, replacement, reason in ABBREVIATION_EXPANSIONS:
        new_text, count = re.subn(pattern, replacement, text, flags=re.IGNORECASE)
        if count > 0 and new_text != text:
            diff_items.append(
                CleaningDiffItem(
                    original=text,
                    normalized=new_text,
                    reason=reason,
                )
            )
            text = new_text

    # Fix multi-word and single-word Tamil transliteration / misspellings
    for wrong, right in SPELLING_AND_TRANSLITERATION_MAP.items():
        pattern = r"\b" + re.escape(wrong) + r"\b"
        new_text, count = re.subn(pattern, right, text, flags=re.IGNORECASE)
        if count > 0 and new_text != text:
            diff_items.append(
                CleaningDiffItem(
                    original=wrong,
                    normalized=right,
                    reason=f"Normalized transliteration/spelling '{wrong}' -> '{right}'",
                )
            )
            text = new_text

    # Fuzzy city spelling cleanup on comma-delimited tokens
    words = text.split(" ")
    words = _apply_fuzzy_city_fix(words, diff_items)
    text = " ".join(words)

    # Normalize spacing around commas & hyphens again
    text = re.sub(r"\s*,\s*", ", ", text)
    text = re.sub(r"\s{2,}", " ", text).strip(" ,")

    return CleaningResult(
        original_address=original,
        cleaned_address=text,
        diff_items=diff_items,
    )
