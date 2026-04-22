import tempfile
from pathlib import Path

import cv2
import numpy as np
from passporteye import read_mrz

from app.core.file_validation import get_file_extension
from app.services.mrz_extractor import (
    format_mrz_name,
    normalize_mrz_document_number,
    parse_mrz_birth_date,
    parse_mrz_expiration_date,
    resolve_country_name,
)


IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".tif",
    ".tiff",
    ".bmp",
    ".webp",
}


def _save_temp_document(filename: str, content: bytes) -> Path:
    extension = get_file_extension(filename) or ".jpg"
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=extension)
    temp_file.write(content)
    temp_file.close()

    return Path(temp_file.name)


def _save_temp_image(image: np.ndarray, suffix: str = ".jpg") -> Path:
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    cv2.imwrite(temp_file.name, image)
    temp_file.close()

    return Path(temp_file.name)


def _decode_image(content: bytes) -> np.ndarray | None:
    image_array = np.frombuffer(content, np.uint8)

    return cv2.imdecode(image_array, cv2.IMREAD_COLOR)


def _build_preprocessed_images(image: np.ndarray) -> list[np.ndarray]:
    grayscale = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    scaled = cv2.resize(grayscale, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    equalized = cv2.equalizeHist(scaled)
    denoised = cv2.fastNlMeansDenoising(equalized, h=10)
    adaptive_threshold = cv2.adaptiveThreshold(
        denoised,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        9,
    )
    otsu_threshold = cv2.threshold(
        denoised,
        0,
        255,
        cv2.THRESH_BINARY + cv2.THRESH_OTSU,
    )[1]

    return [
        image,
        cv2.cvtColor(scaled, cv2.COLOR_GRAY2BGR),
        cv2.cvtColor(equalized, cv2.COLOR_GRAY2BGR),
        cv2.cvtColor(adaptive_threshold, cv2.COLOR_GRAY2BGR),
        cv2.cvtColor(otsu_threshold, cv2.COLOR_GRAY2BGR),
    ]


def _format_passporteye_name(names: str | None, surname: str | None) -> str | None:
    parts = [names, surname]
    full_name = " ".join(part.strip() for part in parts if part and part.strip())

    return full_name.title() if full_name else None


def _fields_from_passporteye_mrz(mrz) -> dict[str, str | None]:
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


def _has_required_mrz_fields(fields: dict[str, str | None]) -> bool:
    return bool(
        fields.get("document_number")
        and fields.get("date_of_birth")
        and fields.get("expiration_date")
    )


def _read_mrz_from_path(path: Path) -> dict[str, str | None]:
    mrz = read_mrz(str(path))

    if not mrz:
        return {}

    fields = _fields_from_passporteye_mrz(mrz)

    return fields if _has_required_mrz_fields(fields) else {}


def _read_mrz_from_image_variants(content: bytes) -> dict[str, str | None]:
    image = _decode_image(content)

    if image is None:
        return {}

    for variant in _build_preprocessed_images(image):
        temp_path = _save_temp_image(variant)

        try:
            fields = _read_mrz_from_path(temp_path)

            if fields:
                return fields
        finally:
            temp_path.unlink(missing_ok=True)

    return {}


def read_passport_mrz_from_document(filename: str, content: bytes) -> dict[str, str | None]:
    extension = get_file_extension(filename)

    if extension in IMAGE_EXTENSIONS:
        image_fields = _read_mrz_from_image_variants(content)

        if image_fields:
            return image_fields

    temp_path = _save_temp_document(filename, content)

    try:
        return _read_mrz_from_path(temp_path)
    finally:
        temp_path.unlink(missing_ok=True)
