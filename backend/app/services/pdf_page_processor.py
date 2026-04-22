import fitz


def render_pdf_pages_to_images(file_bytes: bytes) -> list[tuple[int, bytes]]:
    document = fitz.open(stream=file_bytes, filetype="pdf")
    rendered_pages: list[tuple[int, bytes]] = []

    for page_index, page in enumerate(document):
        pixmap = page.get_pixmap(matrix=fitz.Matrix(3, 3), alpha=False)
        image_bytes = pixmap.tobytes("png")
        rendered_pages.append((page_index + 1, image_bytes))

    return rendered_pages
