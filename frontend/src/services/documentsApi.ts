export type ExtractedField = {
  value: string | null;
  confidence: number;
  source: string;
};

export type ExtractedDocumentFields = {
  full_name: ExtractedField;
  document_number: ExtractedField;
  date_of_birth: ExtractedField;
  nationality: ExtractedField;
  expiration_date: ExtractedField;
};

export type DocumentExtractionResponse = {
  document_id: string;
  filename: string;
  content_type: string | null;
  size_bytes: number;
  extension: string;
  status: string;
  extraction_method: string;
  extracted_text: string;
  text_length: number;
  fields: ExtractedDocumentFields;
};

export type PageExtractionResult = {
  page_number: number;
  result: DocumentExtractionResponse;
};

export type PdfPagesExtractionResponse = {
  filename: string;
  total_pages: number;
  processed: number;
  failed: number;
  results: PageExtractionResult[];
  errors: Array<{
    page_number: number;
    error: string;
  }>;
};

const API_BASE_URL = "http://127.0.0.1:8000";

export async function extractDocument(file: File): Promise<DocumentExtractionResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE_URL}/api/documents/extract`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || "Could not extract document.");
  }

  return response.json();
}

export async function extractPdfPages(file: File): Promise<PdfPagesExtractionResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE_URL}/api/documents/extract-pdf-pages`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || "Could not extract PDF pages.");
  }

  return response.json();
}

export async function listDocuments(): Promise<DocumentExtractionResponse[]> {
  const response = await fetch(`${API_BASE_URL}/api/documents`);

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || "Could not load documents.");
  }

  return response.json();
}

export async function updateDocumentFields(
  documentId: string,
  fields: Partial<Record<keyof ExtractedDocumentFields, string>>,
): Promise<DocumentExtractionResponse> {
  const response = await fetch(`${API_BASE_URL}/api/documents/${documentId}/fields`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(fields),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || "Could not update document fields.");
  }

  return response.json();
}

export function getExportJsonUrl() {
  return `${API_BASE_URL}/api/documents/export/json`;
}

export function getExportCsvUrl() {
  return `${API_BASE_URL}/api/documents/export/csv`;
}
