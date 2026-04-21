from pathlib import Path
from uuid import uuid4

from app.core.file_validation import get_file_extension

UPLOADS_DIR = Path("storage/uploads")


def create_document_id() -> str:
    return uuid4().hex


def save_uploaded_document(document_id: str, filename: str, content: bytes) -> Path:
    extension = get_file_extension(filename)
    document_path = UPLOADS_DIR / f"{document_id}{extension}"
    document_path.write_bytes(content)

    return document_path
