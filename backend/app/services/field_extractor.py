import re
from datetime import date

import pycountry

from app.schemas.extracted_fields import ExtractedDocumentFields, ExtractedField


DATE_PATTERN = re.compile(r"\b(\d{2}[/-]\d{2}[/-]\d{4}|\d{4}[/-]\d{2}[/-]\d{2})\b")
DOCUMENT_NUMBER_PATTERN = re.compile(r"\b([A-Z]{1,3}\d{6,9}[A-Z0-9]?)\b", re.IGNORECASE)
NATIONALITY_PATTERN = re.compile(r"\b(nationality|nacionalidad)\s*[:\-]?\s*([A-Za-z ]{3,})", re.IGNORECASE)
NAME_PATTERN = re.compile(r"\b(name|nombre|full name)\s*[:\-]?\s*([A-Za-z ]{5,})", re.IGNORECASE)

MRZ_COUNTRY_OVERRIDES = {
    "D": "Germany",
    "D<<": "Germany",
    "GBD": "British Overseas Territories Citizen",
    "GBN": "British National Overseas",
    "GBO": "British Overseas Citizen",
    "GBP": "British Protected Person",
    "GBR": "United Kingdom",
    "GBS": "British Subject",
    "UNA": "United Nations Specialized Agency",
    "UNK": "United Nations Interim Administration Mission in Kosovo",
    "UNO": "United Nations Organization",
    "XBA": "African Development Bank",
    "XCC": "Caribbean Community",
    "XCO": "Common Market for Eastern and Southern Africa",
    "XEC": "Economic Community of West African States",
    "XOM": "Sovereign Military Order of Malta",
    "XPO": "International Criminal Police Organization",
    "XIM": "African Export-Import Bank",
    "XDC": "Diplomatic Courier",
    "XXA": "Stateless Person",
    "XXB": "Refugee",
    "XXC": "Refugee",
    "XXX": "Unspecified Nationality",
}


def _field(value: str | None, confidence: float, source: str = "rules") -> ExtractedField:
    cleaned_value = value.strip() if value else None

    return ExtractedField(
        value=cleaned_value,
        confidence=confidence if cleaned_value else 0.0,
        source=source,
    )


def _normalize_ocr_text(text: str) -> str:
    return (
        text.upper()
        .replace(" ", "")
        .replace("\n", "")
        .replace("\r", "")
        .replace("?", "<")
    )


def _resolve_country_name(code: str | None) -> str | None:
    if not code:
        return None

    cleaned_code = code.replace("<", "").upper()

    if not cleaned_code:
        return None

    if cleaned_code in MRZ_COUNTRY_OVERRIDES:
        return MRZ_COUNTRY_OVERRIDES[cleaned_code]

    country = pycountry.countries.get(alpha_3=cleaned_code)

    if country:
        return country.name

    return cleaned_code


def _mrz_character_value(character: str) -> int:
    if character == "<":
        return 0

    if character.isdigit():
        return int(character)

    if "A" <= character <= "Z":
        return ord(character) - ord("A") + 10

    return 0


def _calculate_mrz_check_digit(value: str) -> str:
    weights = [7, 3, 1]
    total = 0

    for index, character in enumerate(value):
        total += _mrz_character_value(character) * weights[index % len(weights)]

    return str(total % 10)


def _normalize_document_field_candidate(value: str) -> str:
    cleaned = value.replace("<", "").upper()

    if not cleaned:
        return cleaned

    first_character = cleaned[0]
    remaining_characters = cleaned[1:]

    digit_corrections = {
        "O": "0",
        "Q": "0",
        "I": "1",
        "L": "1",
        "S": "5",
    }

    normalized_remaining_characters = "".join(
        digit_corrections.get(character, character) for character in remaining_characters
    )

    return f"{first_character}{normalized_remaining_characters}"


def _build_document_number_candidates(raw_field: str) -> list[str]:
    normalized = _normalize_document_field_candidate(raw_field)
    candidates: list[str] = []

    if not normalized:
        return candidates

    first_character_options = [normalized[0]]

    if normalized[0] in {"0", "O", "8", "B"}:
        first_character_options.extend(["B", "O"])

    for first_character in first_character_options:
        candidate = f"{first_character}{normalized[1:]}"
        candidates.append(candidate)

        if len(candidate) == 9 and candidate.startswith("B00"):
            candidates.append(f"B{candidate[2:]}")

        if len(candidate) == 9:
            candidates.append(candidate[:8])

    unique_candidates: list[str] = []

    for candidate in candidates:
        if candidate and candidate not in unique_candidates:
            unique_candidates.append(candidate)

    return unique_candidates


def _normalize_mrz_document_number(raw_field: str | None, check_digit: str | None) -> str | None:
    if not raw_field:
        return None

    candidates = _build_document_number_candidates(raw_field)

    for candidate in candidates:
        padded_candidate = candidate.ljust(9, "<")

        if check_digit and _calculate_mrz_check_digit(padded_candidate) == check_digit:
            return candidate

    return candidates[0] if candidates else None


def _format_mrz_name(raw_name: str) -> str | None:
    name_parts = raw_name.split("<<", maxsplit=1)

    if len(name_parts) != 2:
        return None

    surnames = name_parts[0].replace("<", " ").strip()
    given_names = name_parts[1].replace("<", " ").strip()

    full_name = f"{given_names} {surnames}".strip()

    return re.sub(r"\s+", " ", full_name).title()


def _parse_mrz_birth_date(value: str) -> str | None:
    if not re.fullmatch(r"\d{6}", value):
        return None

    year = int(value[:2])
    month = int(value[2:4])
    day = int(value[4:6])

    current_year = date.today().year % 100
    century = 1900 if year > current_year else 2000

    try:
        parsed = date(century + year, month, day)
    except ValueError:
        return None

    return parsed.isoformat()


def _parse_mrz_expiration_date(value: str) -> str | None:
    if not re.fullmatch(r"\d{6}", value):
        return None

    year = int(value[:2])
    month = int(value[2:4])
    day = int(value[4:6])

    try:
        parsed = date(2000 + year, month, day)
    except ValueError:
        return None

    return parsed.isoformat()


def _extract_mrz_fields(text: str) -> dict[str, str | None]:
    normalized = _normalize_ocr_text(text)

    name_match = re.search(r"P<([A-Z]{3})([A-Z<]{8,})", normalized)
    mrz_line_match = re.search(
        r"([A-Z0-9<]{9})(\d)([A-Z]{3})(\d{6})\d?([MF<])(\d{6})",
        normalized,
    )

    country_code = name_match.group(1) if name_match else None
    nationality_code = mrz_line_match.group(3) if mrz_line_match else country_code
    raw_document_field = mrz_line_match.group(1) if mrz_line_match else None
    document_check_digit = mrz_line_match.group(2) if mrz_line_match else None

    return {
        "full_name": _format_mrz_name(name_match.group(2)) if name_match else None,
        "document_number": _normalize_mrz_document_number(raw_document_field, document_check_digit),
        "date_of_birth": _parse_mrz_birth_date(mrz_line_match.group(4)) if mrz_line_match else None,
        "nationality": _resolve_country_name(nationality_code),
        "expiration_date": _parse_mrz_expiration_date(mrz_line_match.group(6)) if mrz_line_match else None,
    }


def extract_structured_fields(text: str) -> ExtractedDocumentFields:
    mrz_fields = _extract_mrz_fields(text)

    dates = DATE_PATTERN.findall(text)
    document_number_match = DOCUMENT_NUMBER_PATTERN.search(text)
    nationality_match = NATIONALITY_PATTERN.search(text)
    name_match = NAME_PATTERN.search(text)

    return ExtractedDocumentFields(
        full_name=_field(
            mrz_fields["full_name"] or (name_match.group(2) if name_match else None),
            0.9 if mrz_fields["full_name"] else 0.72,
            "mrz" if mrz_fields["full_name"] else "rules",
        ),
        document_number=_field(
            mrz_fields["document_number"] or (document_number_match.group(1).upper() if document_number_match else None),
            0.94 if mrz_fields["document_number"] else 0.78,
            "mrz_check_digit" if mrz_fields["document_number"] else "rules",
        ),
        date_of_birth=_field(
            mrz_fields["date_of_birth"] or (dates[0] if dates else None),
            0.88 if mrz_fields["date_of_birth"] else 0.62,
            "mrz" if mrz_fields["date_of_birth"] else "rules",
        ),
        nationality=_field(
            mrz_fields["nationality"] or (nationality_match.group(2) if nationality_match else None),
            0.86 if mrz_fields["nationality"] else 0.65,
            "mrz" if mrz_fields["nationality"] else "rules",
        ),
        expiration_date=_field(
            mrz_fields["expiration_date"] or (dates[-1] if len(dates) > 1 else None),
            0.88 if mrz_fields["expiration_date"] else 0.58,
            "mrz" if mrz_fields["expiration_date"] else "rules",
        ),
    )
