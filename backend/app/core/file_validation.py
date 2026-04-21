from pathlib import Path

ALLOWED_DOCUMENT_EXTENSIONS = {
    ".pdf",
    ".jpg",
    ".jpeg",
    ".png",
    ".tif",
    ".tiff",
    ".bmp",
    ".webp",
    ".heic",
    ".heif",
}


def get_file_extension(filename: str) -> str:
    return Path(filename).suffix.lower()


def is_allowed_document(filename: str) -> bool:
    return get_file_extension(filename) in ALLOWED_DOCUMENT_EXTENSIONS
