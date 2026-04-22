import tempfile
from pathlib import Path

from passporteye import read_mrz

from app.core.file_validation import get_file_extension
from app.services.mrz_extractor import (
    format_mrz_name,
    normalize_mrz_document_number,
    parse_mrz_birth_date,
    parse_mrz_expiration_date,
    resolve_country_name,
)


def _save_temp_document(filename: str, content: bytes) -> Path:
    extension = get_file_extension(filename) or ".jpg"
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=extension)
    temp_file.write(content)
    temp_file.close()

    return Path(temp_file.name)


def _format_passporteye_name(names: str | None, surname: str | None) -> str | None:
    parts = [names, surname]
    full_name = " ".join(part.strip() for part in parts if part and part.strip())

    return full_name.title() if full_name else None


def read_passport_mrz_from_document(filename: str, content: bytes) -> dict[str, str | None]:
    temp_path = _save_temp_document(filename, content)

    try:
        mrz = read_mrz(str(temp_path))

        if not mrz:
            return {}

        data = mrz.to_dict()
        raw_number = data.get("number")
        check_digit = data.get("check_number")

        return {
            "full_name": _format_passporteye_name(data.get("names"), data.get("surname")),
            "document_number": normalize_mrz_document_number(raw_number, check_digit),
            "date_of_birth": parse_mrz_birth_date(data.get("date_of_birth") or ""),
            "nationality": resolve_country_name(data.get("nationality")),
            "expiration_date": parse_mrz_expiration_date(data.get("expiration_date") or ""),
        }
    finally:
        temp_path.unlink(missing_ok=True)
