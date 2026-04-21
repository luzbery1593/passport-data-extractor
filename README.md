# AI Document Extraction Pipeline

A document automation system for extracting structured data from PDFs, scanned documents, and image-based documents.

## Features

- Upload PDF and image documents.
- Extract native text from digital PDFs.
- Use OCR fallback for scanned PDFs.
- Extract text from image documents with OCR.
- Preprocess images with OpenCV before OCR.
- Parse passport MRZ text into structured fields.
- Return confidence scores and extraction sources.
- Store uploaded files with unique document IDs.
- Persist extraction results as JSON.
- Retrieve processed document results.
- Manually review and correct extracted fields.

## Supported File Types

- PDF
- JPG / JPEG
- PNG
- TIFF / TIF
- BMP
- WEBP
- HEIC / HEIF planned

## Backend Stack

- Python
- FastAPI
- PyMuPDF
- OpenCV
- Tesseract OCR
- Pytesseract
- Pydantic

## API Endpoints

### Health Check

GET /health

### Extract Document

POST /api/documents/extract

Accepts a PDF or image file and returns extracted text, structured fields, confidence scores, and the extraction method.

### Get Document Result

GET /api/documents/{document_id}

Returns a previously processed extraction result.

### Update Extracted Fields

PATCH /api/documents/{document_id}/fields

Allows manual review and correction of extracted fields.

## Extraction Methods

The API reports how each document was processed:

- pdf_native_text
- pdf_ocr_fallback
- image_ocr

## Project Status

This project is under active development. The current backend supports document upload, OCR extraction, MRZ parsing, result persistence, and manual review workflows.

## Local Development

cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload

Open:

http://127.0.0.1:8000/docs

## Notes

This project uses synthetic or test documents only. It is designed as a technical demonstration of document processing workflows and should not be used with sensitive personal documents without proper security controls.
