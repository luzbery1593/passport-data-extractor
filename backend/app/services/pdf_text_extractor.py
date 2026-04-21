import fitz


def extract_text_from_pdf_bytes(file_bytes: bytes) -> str:
    document = fitz.open(stream=file_bytes, filetype="pdf")
    pages_text: list[str] = []

    for page in document:
        text = page.get_text("text").strip()
        if text:
            pages_text.append(text)

    return "\n\n".join(pages_text)
