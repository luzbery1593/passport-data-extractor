from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.core.file_validation import ALLOWED_DOCUMENT_EXTENSIONS, is_allowed_document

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

    return {
        "filename": file.filename,
        "content_type": file.content_type,
        "size_bytes": len(content),
        "status": "accepted",
    }
