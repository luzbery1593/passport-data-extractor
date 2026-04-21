import re
from datetime import date

from app.schemas.extracted_fields import ExtractedDocumentFields, ExtractedField


DATE_PATTERN = re.compile(r"\b(\d{2}[/-]\d{2}[/-]\d{4}|\d{4}[/-]\d{2}[/-]\d{2})\b")
DOCUMENT_NUMBER_PATTERN = re.compile(r"\b([A-Z]{1,3}\d{6,9}[A-Z0-9]?)\b", re.IGNORECASE)
NATIONALITY_PATTERN = re.compile(r"\b(nationality|nacionalidad)\s*[:\-]?\s*([A-Za-z ]{3,})", re.IGNORECASE)
NAME_PATTERN = re.compile(r"\b(name|nombre|full name)\s*[:\-]?\s*([A-Za-z ]{5,})", re.IGNORECASE)

COUNTRY_CODES = {
    "ECU": "Ecuadorian",
    "ESP": "Spanish",
    "USA": "American",
    "COL": "Colombian",
    "PER": "Peruvian",
    "VEN": "Venezuelan",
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


def _format_mrz_name(raw_name: str) -> str | None:
    name_parts = raw_name.split("<<", maxsplit=1)

    if len(name_parts) != 2:
        return None

    surnames = name_parts[0].replace("<", " ").strip()
    given_names = name_parts[1].replace("<", " ").strip()

    full_name = f"{given_names} {surnames}".strip()

    return re.sub(r"\s+", " ", full_name).title()


def _parse_mrz_date(value: str) -> str | None:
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


def _extract_mrz_fields(text: str) -> dict[str, str | None]:
    normalized = _normalize_ocr_text(text)

    name_match = re.search(r"P<([A-Z]{3})([A-Z<]{8,})", normalized)
    mrz_line_match = re.search(
        r"([A-Z0-9]{8,9})<*\d?([A-Z]{3})(\d{6})\d?([MF<])(\d{6})",
        normalized,
    )

    country_code = name_match.group(1) if name_match else None
    nationality_code = mrz_line_match.group(2) if mrz_line_match else country_code

    return {
        "full_name": _format_mrz_name(name_match.group(2)) if name_match else None,
        "document_number": mrz_line_match.group(1).replace("<", "") if mrz_line_match else None,
        "date_of_birth": _parse_mrz_date(mrz_line_match.group(3)) if mrz_line_match else None,
        "nationality": COUNTRY_CODES.get(nationality_code or ""),
        "expiration_date": _parse_mrz_date(mrz_line_match.group(5)) if mrz_line_match else None,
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
            0.92 if mrz_fields["document_number"] else 0.78,
            "mrz" if mrz_fields["document_number"] else "rules",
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
