from pydantic import BaseModel

from app.schemas.document import DocumentExtractionResponse


class PageExtractionError(BaseModel):
    page_number: int
    error: str


class PageExtractionResult(BaseModel):
    page_number: int
    result: DocumentExtractionResponse


class PdfPagesExtractionResponse(BaseModel):
    filename: str
    total_pages: int
    processed: int
    failed: int
    results: list[PageExtractionResult]
    errors: list[PageExtractionError]
