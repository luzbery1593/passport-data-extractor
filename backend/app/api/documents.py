from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.core.file_validation import ALLOWED_DOCUMENT_EXTENSIONS, get_file_extension, is_allowed_document
from app.services.pdf_text_extractor import extract_text_from_pdf_bytes

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.post("/extract")
async def extract_document(file: UploadFile = File(...)):
    if not file.filename or not is_allowed_document(file.filename):
        allowed_extensions = ", ".join(sorted(ALLOWED_DOCUMENT_EXTENSIONS))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Allowed extensions: {allowed_extensions}",
        )

    content = await file.read()
    extension = get_file_extension(file.filename)

    extracted_text = ""

    if extension == ".pdf":
        extracted_text = extract_text_from_pdf_bytes(content)

    return {
        "filename": file.filename,
        "content_type": file.content_type,
        "size_bytes": len(content),
        "extension": extension,
        "status": "processed",
        "extracted_text": extracted_text,
        "text_length": len(extracted_text),
    }
