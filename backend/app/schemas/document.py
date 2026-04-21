from pydantic import BaseModel

from app.schemas.extracted_fields import ExtractedDocumentFields


class DocumentExtractionResponse(BaseModel):
    document_id: str
    filename: str
    content_type: str | None
    size_bytes: int
    extension: str
    status: str
    extraction_method: str
    extracted_text: str
    text_length: int
    fields: ExtractedDocumentFields
