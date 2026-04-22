import re

from app.schemas.extracted_fields import ExtractedDocumentFields, ExtractedField
from app.services.mrz_extractor import extract_mrz_fields


DATE_PATTERN = re.compile(r"\b(\d{2}[/-]\d{2}[/-]\d{4}|\d{4}[/-]\d{2}[/-]\d{2})\b")
DOCUMENT_NUMBER_PATTERN = re.compile(r"\b([A-Z]{1,3}\d{6,9}[A-Z0-9]?)\b", re.IGNORECASE)
NATIONALITY_PATTERN = re.compile(r"\b(nationality|nacionalidad)\s*[:\-]?\s*([A-Za-z ]{3,})", re.IGNORECASE)
NAME_PATTERN = re.compile(r"\b(name|nombre|full name)\s*[:\-]?\s*([A-Za-z ]{5,})", re.IGNORECASE)


def _field(value: str | None, confidence: float, source: str = "rules") -> ExtractedField:
    cleaned_value = value.strip() if value else None

    return ExtractedField(
        value=cleaned_value,
        confidence=confidence if cleaned_value else 0.0,
        source=source,
    )


def extract_structured_fields(text: str) -> ExtractedDocumentFields:
    mrz_fields = extract_mrz_fields(text)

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
