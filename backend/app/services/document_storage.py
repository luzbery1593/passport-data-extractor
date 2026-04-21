import json
from pathlib import Path
from uuid import uuid4

from app.core.file_validation import get_file_extension

UPLOADS_DIR = Path("storage/uploads")
RESULTS_DIR = Path("storage/results")


def create_document_id() -> str:
    return uuid4().hex


def save_uploaded_document(document_id: str, filename: str, content: bytes) -> Path:
    extension = get_file_extension(filename)
    document_path = UPLOADS_DIR / f"{document_id}{extension}"
    document_path.write_bytes(content)

    return document_path


def save_extraction_result(document_id: str, result: dict) -> Path:
    result_path = RESULTS_DIR / f"{document_id}.json"
    result_path.write_text(json.dumps(result, indent=2), encoding="utf-8")

    return result_path


def load_extraction_result(document_id: str) -> dict | None:
    result_path = RESULTS_DIR / f"{document_id}.json"

    if not result_path.exists():
        return None

    return json.loads(result_path.read_text(encoding="utf-8"))


def list_extraction_results() -> list[dict]:
    results: list[dict] = []

    for result_path in sorted(RESULTS_DIR.glob("*.json")):
        result = json.loads(result_path.read_text(encoding="utf-8"))
        results.append(result)

    return results
