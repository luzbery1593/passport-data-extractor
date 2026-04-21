import cv2
import fitz
import numpy as np

from app.services.image_ocr_extractor import extract_text_from_image_array


def _extract_native_text(document: fitz.Document) -> str:
    pages_text: list[str] = []

    for page in document:
        text = page.get_text("text").strip()
        if text:
            pages_text.append(text)

    return "\n\n".join(pages_text)


def _render_page_to_image(page: fitz.Page) -> np.ndarray:
    pixmap = page.get_pixmap(matrix=fitz.Matrix(3, 3), alpha=False)
    image = np.frombuffer(pixmap.samples, dtype=np.uint8).reshape(
        pixmap.height,
        pixmap.width,
        pixmap.n,
    )

    return cv2.cvtColor(image, cv2.COLOR_RGB2BGR)


def _extract_ocr_text(document: fitz.Document) -> str:
    pages_text: list[str] = []

    for page in document:
        image = _render_page_to_image(page)
        text = extract_text_from_image_array(image)
        if text:
            pages_text.append(text)

    return "\n\n".join(pages_text)


def extract_text_from_pdf_bytes(file_bytes: bytes) -> tuple[str, str]:
    document = fitz.open(stream=file_bytes, filetype="pdf")

    native_text = _extract_native_text(document)
    if native_text:
        return native_text, "pdf_native_text"

    ocr_text = _extract_ocr_text(document)

    return ocr_text, "pdf_ocr_fallback"
