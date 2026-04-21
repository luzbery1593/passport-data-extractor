from pydantic import BaseModel


class ExtractedField(BaseModel):
    value: str | None = None
    confidence: float
    source: str


class ExtractedDocumentFields(BaseModel):
    full_name: ExtractedField
    document_number: ExtractedField
    date_of_birth: ExtractedField
    nationality: ExtractedField
    expiration_date: ExtractedField
