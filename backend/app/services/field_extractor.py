import re

from app.schemas.extracted_fields import ExtractedDocumentFields, ExtractedField


DATE_PATTERN = re.compile(r"\b(\d{2}[/-]\d{2}[/-]\d{4}|\d{4}[/-]\d{2}[/-]\d{2})\b")
DOCUMENT_NUMBER_PATTERN = re.compile(r"\b([A-Z]{1,3}\d{6,9}[A-Z0-9]?)\b", re.IGNORECASE)
NATIONALITY_PATTERN = re.compile(r"\b(nationality|nacionalidad)\s*[:\-]?\s*([A-Za-zÁÉÍÓÚÜÑáéíóúüñ ]{3,})", re.IGNORECASE)
NAME_PATTERN = re.compile(r"\b(name|nombre|full name)\s*[:\-]?\s*([A-Za-zÁÉÍÓÚÜÑáéíóúüñ ]{5,})", re.IGNORECASE)


def _field(value: str | None, confidence: float, source: str = "rules") -> ExtractedField:
    return ExtractedField(
        value=value.strip() if value else None,
        confidence=confidence if value else 0.0,
        source=source,
    )


def extract_structured_fields(text: str) -> ExtractedDocumentFields:
    dates = DATE_PATTERN.findall(text)
    document_number_match = DOCUMENT_NUMBER_PATTERN.search(text)
    nationality_match = NATIONALITY_PATTERN.search(text)
    name_match = NAME_PATTERN.search(text)

    return ExtractedDocumentFields(
        full_name=_field(name_match.group(2) if name_match else None, 0.72),
        document_number=_field(document_number_match.group(1).upper() if document_number_match else None, 0.78),
        date_of_birth=_field(dates[0] if dates else None, 0.62),
        nationality=_field(nationality_match.group(2) if nationality_match else None, 0.65),
        expiration_date=_field(dates[-1] if len(dates) > 1 else None, 0.58),
    )
