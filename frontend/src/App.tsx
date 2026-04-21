import { ChangeEvent, useMemo, useState } from "react";
import { FileCheck2, FileSearch, ShieldCheck, UploadCloud } from "lucide-react";
import "./App.css";
import {
  DocumentExtractionResponse,
  ExtractedDocumentFields,
  extractDocument,
  updateDocumentFields,
} from "./services/documentsApi";

const fieldLabels: Record<keyof ExtractedDocumentFields, string> = {
  full_name: "Full name",
  document_number: "Document number",
  date_of_birth: "Date of birth",
  nationality: "Nationality",
  expiration_date: "Expiration date",
};

const emptyFieldValues: Record<keyof ExtractedDocumentFields, string> = {
  full_name: "",
  document_number: "",
  date_of_birth: "",
  nationality: "",
  expiration_date: "",
};

function App() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [result, setResult] = useState<DocumentExtractionResponse | null>(null);
  const [fieldValues, setFieldValues] = useState(emptyFieldValues);
  const [isExtracting, setIsExtracting] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");

  const detectedDocument = useMemo(() => {
    if (!result?.extracted_text) {
      return "Waiting for upload";
    }

    return result.extracted_text.toLowerCase().includes("passport") ||
      result.extracted_text.toLowerCase().includes("pasaporte")
      ? "Passport"
      : "Document";
  }, [result]);

  function syncFields(response: DocumentExtractionResponse) {
    setFieldValues({
      full_name: response.fields.full_name.value ?? "",
      document_number: response.fields.document_number.value ?? "",
      date_of_birth: response.fields.date_of_birth.value ?? "",
      nationality: response.fields.nationality.value ?? "",
      expiration_date: response.fields.expiration_date.value ?? "",
    });
  }

  async function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];

    if (!file) {
      return;
    }

    setSelectedFile(file);
    setResult(null);
    setErrorMessage("");
    setIsExtracting(true);

    try {
      const response = await extractDocument(file);
      setResult(response);
      syncFields(response);
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Unexpected extraction error.");
    } finally {
      setIsExtracting(false);
    }
  }

  async function handleSaveReview() {
    if (!result) {
      return;
    }

    setErrorMessage("");
    setIsSaving(true);

    try {
      const response = await updateDocumentFields(result.document_id, fieldValues);
      setResult(response);
      syncFields(response);
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Unexpected review error.");
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <main className="app-shell">
      <section className="topbar">
        <div>
          <p className="eyebrow">Document automation workspace</p>
          <h1>AI Document Extraction Pipeline</h1>
        </div>
        <div className="status-pill">
          <ShieldCheck size={18} />
          Local processing demo
        </div>
      </section>

      <section className="metrics-grid">
        <article className="metric-card">
          <FileSearch size={22} />
          <div>
            <span>Extraction method</span>
            <strong>{result?.extraction_method.replaceAll("_", " ") ?? "No document yet"}</strong>
          </div>
        </article>

        <article className="metric-card">
          <FileCheck2 size={22} />
          <div>
            <span>Detected document</span>
            <strong>{detectedDocument}</strong>
          </div>
        </article>

        <article className="metric-card">
          <ShieldCheck size={22} />
          <div>
            <span>Review status</span>
            <strong>{result?.status ?? "Pending"}</strong>
          </div>
        </article>
      </section>

      <section className="workspace-grid">
        <article className="upload-panel">
          <label className="upload-box">
            <UploadCloud size={40} />
            <h2>{isExtracting ? "Processing document" : "Upload a document"}</h2>
            <p>PDF, JPG, PNG, TIFF, BMP, WEBP, HEIC or HEIF</p>
            <span className="upload-button">{isExtracting ? "Reading file..." : "Choose file"}</span>
            <input
              accept=".pdf,.jpg,.jpeg,.png,.tif,.tiff,.bmp,.webp,.heic,.heif"
              disabled={isExtracting}
              onChange={handleFileChange}
              type="file"
            />
          </label>

          {errorMessage ? <p className="error-message">{errorMessage}</p> : null}

          <div className="document-preview">
            <div className="preview-header">
              <span>Current file</span>
              <strong>{selectedFile?.name ?? "No file selected"}</strong>
            </div>
            <div className="preview-body">
              {result?.extracted_text ? (
                <p>{result.extracted_text}</p>
              ) : (
                <p>Extracted text will appear here after processing.</p>
              )}
            </div>
          </div>
        </article>

        <article className="review-panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Structured data</p>
              <h2>Review extracted fields</h2>
            </div>
            <button
              className="secondary-button"
              disabled={!result || isSaving}
              onClick={handleSaveReview}
              type="button"
            >
              {isSaving ? "Saving..." : "Save review"}
            </button>
          </div>

          <div className="fields-list">
            {(Object.keys(fieldLabels) as Array<keyof ExtractedDocumentFields>).map((fieldName) => {
              const field = result?.fields[fieldName];

              return (
                <label className="field-row" key={fieldName}>
                  <span>{fieldLabels[fieldName]}</span>
                  <input
                    disabled={!result}
                    onChange={(event) =>
                      setFieldValues((currentValues) => ({
                        ...currentValues,
                        [fieldName]: event.target.value,
                      }))
                    }
                    value={fieldValues[fieldName]}
                  />
                  <small>
                    {field ? `${Math.round(field.confidence * 100)}% confidence · ${field.source}` : "Pending"}
                  </small>
                </label>
              );
            })}
          </div>
        </article>
      </section>
    </main>
  );
}

export default App;
