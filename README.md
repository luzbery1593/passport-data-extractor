# Passport Data Extractor

A passport OCR and MRZ extraction system for processing passport PDFs, scanned documents, and image-based documents.

The project extracts structured passport data, validates MRZ fields, supports manual review, saves processed records internally, and exports reviewed data as CSV or JSON.

## Overview

Passport Data Extractor is designed for passport-focused document automation workflows.

It processes uploaded passport files, extracts MRZ and OCR data, validates key fields, and provides a clean review interface where extracted data can be corrected and saved automatically.

## Features

- Upload passport documents as PDF or image files.
- Support digital PDFs, scanned PDFs, and image-based documents.
- Extract MRZ data using PassportEye.
- Use OCR fallback for scanned or difficult documents.
- Apply image preprocessing before MRZ extraction.
- Retry MRZ extraction on enhanced image variants.
- Validate passport numbers using MRZ check digits.
- Parse passport holder name, passport number, date of birth, nationality, and expiration date.
- Resolve international country codes using ISO alpha-3 codes.
- Store uploaded documents with unique document IDs.
- Persist extraction results as JSON.
- Retrieve processed passport records.
- Manually review and correct extracted fields.
- Autosave reviewed data.
- Export all processed records as CSV or JSON.
- Include test coverage for MRZ parsing logic.

## Supported File Types

- PDF
- JPG / JPEG
- PNG
- TIFF / TIF
- BMP
- WEBP
- HEIC / HEIF planned

## Extracted Fields

- Full name
- Passport number
- Date of birth
- Nationality
- Expiration date

## Backend Stack

- Python
- FastAPI
- PassportEye
- PyMuPDF
- OpenCV
- Tesseract OCR
- Pytesseract
- Pydantic
- Pycountry
- Pytest

## Frontend Stack

- React
- TypeScript
- Vite
- Lucide React
- CSS

## API Endpoints

### Health Check

GET /health

### Extract Passport Data

POST /api/documents/extract

Accepts a passport PDF or image and returns extracted text, structured fields, confidence values, extraction source, and processing method.

### List Processed Records

GET /api/documents

Returns all processed passport records stored internally.

### Get Passport Result

GET /api/documents/{document_id}

Returns one processed passport result by document ID.

### Update Extracted Fields

PATCH /api/documents/{document_id}/fields

Allows manual review and correction of extracted fields. Corrected fields are saved with source manual.

### Export JSON

GET /api/documents/export/json

Exports all processed passport records as JSON.

### Export CSV

GET /api/documents/export/csv

Exports all processed passport records as CSV.

## Extraction Strategy

The backend uses a layered passport extraction workflow:

1. PassportEye attempts MRZ extraction from the original document.
2. Image variants are generated with contrast, scaling, denoising, and thresholding.
3. PassportEye retries MRZ extraction on enhanced image variants.
4. OCR fallback extracts text from PDFs and images when needed.
5. MRZ parsing validates passport numbers with check digits.
6. Structured fields are returned with confidence values and extraction sources.
7. Users can manually correct extracted fields through the review interface.

## Extraction Sources

The API may return fields from:

- passporteye
- mrz_check_digit
- mrz
- rules
- manual

## Project Structure

backend/
  app/
    api/
    core/
    schemas/
    services/
  storage/
    uploads/
    results/
  tests/
  requirements.txt

frontend/
  src/
    services/
  package.json

samples/
docs/
README.md

## Local Development

### Backend

cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload

Backend docs:

http://127.0.0.1:8000/docs

### Frontend

cd frontend
npm install
npm run dev

Frontend app:

http://localhost:5173

## Running Tests

From the backend directory:

source .venv/bin/activate
pytest

## System Dependencies

This project requires Tesseract OCR installed on the system.

On Ubuntu:

sudo apt update
sudo apt install tesseract-ocr tesseract-ocr-spa

## Privacy Notes

This project is designed for synthetic or test passport documents.

Do not commit real passport files, personal documents, or sensitive identity data. Uploaded files and generated results are stored locally and ignored by Git.

## Project Status

MVP complete.

Current capabilities include passport upload, MRZ extraction, OCR fallback, manual review, autosave, internal record storage, CSV/JSON export, enhanced PassportEye preprocessing attempts, and MRZ parser tests.

## Roadmap

- Batch passport upload.
- Dedicated document history view.
- Stronger MRZ region detection.
- More OCR fallback engines.
- PDF report generation.
- Docker setup.
- Additional endpoint tests.
- Synthetic sample passport documents for demos.
