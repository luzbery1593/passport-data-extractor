import csv
import io
import json

from fastapi import APIRouter, File, HTTPException, Response, UploadFile, status

from app.core.file_validation import ALLOWED_DOCUMENT_EXTENSIONS, get_file_extension, is_allowed_document
from app.schemas.batch import PageExtractionError, PageExtractionResult, PdfPagesExtractionResponse
from app.schemas.document import DocumentExtractionResponse
from app.schemas.extracted_fields import DocumentFieldsUpdate, ExtractedField
from app.services.document_storage import (
    create_document_id,
    list_extraction_results,
    load_extraction_result,
    save_extraction_result,
    save_uploaded_document,
)
from app.services.field_extractor import extract_structured_fields
from app.services.image_ocr_extractor import extract_text_from_image_bytes
from app.services.passport_mrz_reader import read_passport_mrz_from_document
from app.services.pdf_page_processor import render_pdf_pages_to_images
from app.services.pdf_text_extractor import extract_text_from_pdf_bytes

router = APIRouter(prefix="/api/documents", tags=["documents"])

IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".tif",
    ".tiff",
    ".bmp",
    ".webp",
}


def _merge_passport_mrz_fields(response: DocumentExtractionResponse, mrz_fields: dict[str, str | None]) -> None:
    if not mrz_fields:
        return

    for field_name, value in mrz_fields.items():
        if not value or not hasattr(response.fields, field_name):
            continue

        setattr(
            response.fields,
            field_name,
            ExtractedField(value=value, confidence=0.97, source="passporteye"),
        )


def _process_document_upload(filename: str, content_type: str | None, content: bytes) -> DocumentExtractionResponse:
    if not filename or not is_allowed_document(filename):
        allowed_extensions = ", ".join(sorted(ALLOWED_DOCUMENT_EXTENSIONS))
        raise ValueError(f"Unsupported file type. Allowed extensions: {allowed_extensions}")

    extension = get_file_extension(filename)
    document_id = create_document_id()
    save_uploaded_document(document_id, filename, content)

    passport_mrz_fields = read_passport_mrz_from_document(filename, content)

    extracted_text = ""
    extraction_method = "unsupported"

    if extension == ".pdf":
        extracted_text, extraction_method = extract_text_from_pdf_bytes(content)
    elif extension in IMAGE_EXTENSIONS:
        extracted_text = extract_text_from_image_bytes(content)
        extraction_method = "image_ocr"

    fields = extract_structured_fields(extracted_text)

    response = DocumentExtractionResponse(
        document_id=document_id,
        filename=filename,
        content_type=content_type,
        size_bytes=len(content),
        extension=extension,
        status="processed",
        extraction_method="passporteye_mrz" if passport_mrz_fields else extraction_method,
        extracted_text=extracted_text,
        text_length=len(extracted_text),
        fields=fields,
    )

    _merge_passport_mrz_fields(response, passport_mrz_fields)
    save_extraction_result(document_id, response.model_dump())

    return response


@router.post("/extract", response_model=DocumentExtractionResponse)
async def extract_document(file: UploadFile = File(...)):
    content = await file.read()

    try:
        return _process_document_upload(file.filename or "", file.content_type, content)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error


@router.post("/extract-pdf-pages", response_model=PdfPagesExtractionResponse)
async def extract_pdf_pages(file: UploadFile = File(...)):
    if not file.filename or get_file_extension(file.filename) != ".pdf":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are supported for page extraction.",
        )

    content = await file.read()

    try:
        rendered_pages = render_pdf_pages_to_images(content)
    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Could not render PDF pages: {error}",
        ) from error

    results: list[PageExtractionResult] = []
    errors: list[PageExtractionError] = []

    for page_number, page_image_bytes in rendered_pages:
        page_filename = f"{file.filename}-page-{page_number}.png"

        try:
            result = _process_document_upload(
                filename=page_filename,
                content_type="image/png",
                content=page_image_bytes,
            )
            results.append(PageExtractionResult(page_number=page_number, result=result))
        except Exception as error:
            errors.append(PageExtractionError(page_number=page_number, error=str(error)))

    return PdfPagesExtractionResponse(
        filename=file.filename,
        total_pages=len(rendered_pages),
        processed=len(results),
        failed=len(errors),
        results=results,
        errors=errors,
    )


@router.get("", response_model=list[DocumentExtractionResponse])
def list_document_results():
    results = list_extraction_results()

    return [DocumentExtractionResponse(**result) for result in results]


@router.get("/export/json")
def export_document_results_json():
    results = list_extraction_results()
    content = json.dumps(results, indent=2)

    return Response(
        content=content,
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=passport-results.json"},
    )


@router.get("/export/csv")
def export_document_results_csv():
    results = list_extraction_results()
    output = io.StringIO()

    fieldnames = [
        "document_id",
        "filename",
        "status",
        "extraction_method",
        "full_name",
        "passport_number",
        "date_of_birth",
        "nationality",
        "expiration_date",
    ]

    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()

    for result in results:
        fields = result.get("fields", {})

        writer.writerow(
            {
                "document_id": result.get("document_id"),
                "filename": result.get("filename"),
                "status": result.get("status"),
                "extraction_method": result.get("extraction_method"),
                "full_name": fields.get("full_name", {}).get("value"),
                "passport_number": fields.get("document_number", {}).get("value"),
                "date_of_birth": fields.get("date_of_birth", {}).get("value"),
                "nationality": fields.get("nationality", {}).get("value"),
                "expiration_date": fields.get("expiration_date", {}).get("value"),
            }
        )

    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=passport-results.csv"},
    )


@router.get("/{document_id}", response_model=DocumentExtractionResponse)
def get_document_result(document_id: str):
    result = load_extraction_result(document_id)

    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document result not found.",
        )

    return DocumentExtractionResponse(**result)


@router.patch("/{document_id}/fields", response_model=DocumentExtractionResponse)
def update_document_fields(document_id: str, fields_update: DocumentFieldsUpdate):
    result = load_extraction_result(document_id)

    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document result not found.",
        )

    response = DocumentExtractionResponse(**result)
    updates = fields_update.model_dump(exclude_none=True)

    for field_name, value in updates.items():
        setattr(
            response.fields,
            field_name,
            ExtractedField(value=value, confidence=1.0, source="manual"),
        )

    response.status = "reviewed"
    save_extraction_result(document_id, response.model_dump())

    return response
