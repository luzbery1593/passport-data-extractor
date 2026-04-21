from fastapi import FastAPI

from app.api.documents import router as documents_router

app = FastAPI(
    title="AI Document Extraction Pipeline",
    description="Backend API for extracting structured data from PDFs and image-based documents.",
    version="0.1.0",
)

app.include_router(documents_router)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "document-extraction-api",
    }
