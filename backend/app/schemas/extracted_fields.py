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


class DocumentFieldsUpdate(BaseModel):
    full_name: str | None = None
    document_number: str | None = None
    date_of_birth: str | None = None
    nationality: str | None = None
    expiration_date: str | None = None
