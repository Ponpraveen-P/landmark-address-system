"""Unit tests for text cleaner, address parser, and landmark extractor."""

from app.parsers.address_parser import parse_address
from app.parsers.text_cleaner import clean_address


def test_clean_abbreviations_and_misspellings():
    raw = "D.No 23, Gandhi Rd, nr Sivakashi Bustand, Virudhunagr, TN 626123"
    res = clean_address(raw)
    assert "Door No. 23" in res.cleaned_address
    assert "Road" in res.cleaned_address
    assert "near" in res.cleaned_address.lower()
    assert "Sivakasi" in res.cleaned_address
    assert "Bus Stand" in res.cleaned_address
    assert "Virudhunagar" in res.cleaned_address
    assert "Tamil Nadu" in res.cleaned_address
    assert len(res.diff_items) >= 3


def test_parse_complete_tn_address_with_landmarks():
    raw = "No 7B, Kamarajar Road, Near Periyar Bus Stand, Behind Meenakshi Temple, Madurai, Tamil Nadu 625001"
    cleaned = clean_address(raw).cleaned_address
    parsed = parse_address(cleaned)

    assert parsed.house_no.value == "7B"
    assert parsed.house_no.status == "found"
    assert parsed.street.value == "Kamarajar Road"
    assert parsed.city.value == "Madurai"
    assert parsed.district.value == "Madurai"
    assert parsed.state.value == "Tamil Nadu"
    assert parsed.pin.value == "625001"

    lm_names = [lm.landmark_name for lm in parsed.landmarks]
    assert any("Periyar Bus Stand" in n for n in lm_names)
    assert any("Meenakshi Temple" in n for n in lm_names)
    types = {lm.landmark_type for lm in parsed.landmarks}
    assert "bus_stand" in types
    assert "temple" in types


def test_parse_missing_city_and_pin():
    raw = "Opp Govt Hospital, RS Puram"
    cleaned = clean_address(raw).cleaned_address
    parsed = parse_address(cleaned)

    assert parsed.house_no.status == "missing"
    assert parsed.city.status == "missing"
    assert parsed.pin.status == "missing"
    assert parsed.area.value == "RS Puram"
    assert len(parsed.landmarks) == 1
    assert parsed.landmarks[0].landmark_type == "hospital"
    assert parsed.landmarks[0].relation == "opposite"


def test_parse_transliteration_kovil_salai():
    raw = "No 9, Bypass Salai, nr Mariamman Kovil, Virudhunagar 626001"
    cleaned = clean_address(raw).cleaned_address
    parsed = parse_address(cleaned)

    assert parsed.house_no.value == "9"
    assert parsed.city.value == "Virudhunagar"
    assert parsed.district.value == "Virudhunagar"
    assert parsed.pin.value == "626001"
    assert any(lm.landmark_type == "temple" for lm in parsed.landmarks)
