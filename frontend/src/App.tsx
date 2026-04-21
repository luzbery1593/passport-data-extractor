import { ChangeEvent, useEffect, useRef, useState } from "react";
import { Download, UploadCloud } from "lucide-react";
import "./App.css";
import {
  DocumentExtractionResponse,
  ExtractedDocumentFields,
  extractDocument,
  getExportCsvUrl,
  getExportJsonUrl,
  listDocuments,
  updateDocumentFields,
} from "./services/documentsApi";

const fieldLabels: Record<keyof ExtractedDocumentFields, string> = {
  full_name: "Full name",
  document_number: "Passport number",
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

function getFieldStatus(source?: string) {
  if (source === "manual") {
    return "Edited";
  }

  if (source) {
    return "Extracted";
  }

  return "Pending";
}

function App() {
  const [result, setResult] = useState<DocumentExtractionResponse | null>(null);
  const [documents, setDocuments] = useState<DocumentExtractionResponse[]>([]);
  const [fieldValues, setFieldValues] = useState(emptyFieldValues);
  const [isExtracting, setIsExtracting] = useState(false);
  const [saveState, setSaveState] = useState("Ready");
  const [errorMessage, setErrorMessage] = useState("");
  const hasUserEditedFields = useRef(false);

  useEffect(() => {
    loadDocumentHistory();
  }, []);

  useEffect(() => {
    if (!result || !hasUserEditedFields.current) {
      return;
    }

    setSaveState("Saving");

    const timeoutId = window.setTimeout(async () => {
      try {
        const response = await updateDocumentFields(result.document_id, fieldValues);
        setResult(response);
        setDocuments((currentDocuments) =>
          currentDocuments.map((document) =>
            document.document_id === response.document_id ? response : document,
          ),
        );
        setSaveState("Saved");
      } catch (error) {
        setErrorMessage(error instanceof Error ? error.message : "Unexpected review error.");
        setSaveState("Error");
      }
    }, 700);

    return () => window.clearTimeout(timeoutId);
  }, [fieldValues, result]);

  function syncFields(response: DocumentExtractionResponse) {
    hasUserEditedFields.current = false;

    setFieldValues({
      full_name: response.fields.full_name.value ?? "",
      document_number: response.fields.document_number.value ?? "",
      date_of_birth: response.fields.date_of_birth.value ?? "",
      nationality: response.fields.nationality.value ?? "",
      expiration_date: response.fields.expiration_date.value ?? "",
    });

    window.setTimeout(() => {
      hasUserEditedFields.current = true;
    }, 0);
  }

  async function loadDocumentHistory() {
    try {
      const response = await listDocuments();
      setDocuments(response);
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Could not load saved records.");
    }
  }

  async function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];

    if (!file) {
      return;
    }

    setResult(null);
    setErrorMessage("");
    setIsExtracting(true);
    setSaveState("Processing");

    try {
      const response = await extractDocument(file);
      setResult(response);
      syncFields(response);
      setDocuments((currentDocuments) => [response, ...currentDocuments]);
      setSaveState("Saved");
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Unexpected extraction error.");
      setSaveState("Error");
    } finally {
      setIsExtracting(false);
    }
  }

  function handleFieldChange(fieldName: keyof ExtractedDocumentFields, value: string) {
    hasUserEditedFields.current = true;
    setFieldValues((currentValues) => ({
      ...currentValues,
      [fieldName]: value,
    }));
  }

  return (
    <main className="app-shell">
      <section className="topbar">
        <div>
          <p className="eyebrow">Passport OCR processing</p>
          <h1>Passport Data Extractor</h1>
          <p className="subtitle">Extract and review passport data from PDFs, scans, and images.</p>
        </div>

        <div className="topbar-actions">
          <a className="export-button" href={getExportCsvUrl()}>
            <Download size={17} />
            CSV
          </a>
          <a className="export-button" href={getExportJsonUrl()}>
            <Download size={17} />
            JSON
          </a>
        </div>
      </section>

      <section className="workspace-grid">
        <article className="upload-panel">
          <label className="upload-box">
            <UploadCloud size={38} />
            <h2>{isExtracting ? "Processing passport" : "Upload passport"}</h2>
            <p>PDF, JPG, PNG, TIFF, BMP, WEBP, HEIC or HEIF</p>
            <span className="upload-button">{isExtracting ? "Reading file" : "Choose file"}</span>
            <input
              accept=".pdf,.jpg,.jpeg,.png,.tif,.tiff,.bmp,.webp,.heic,.heif"
              disabled={isExtracting}
              onChange={handleFileChange}
              type="file"
            />
          </label>

          {errorMessage ? <p className="error-message">{errorMessage}</p> : null}

          <div className="record-note">
            <strong>Automatic record keeping</strong>
            <span>Reviewed passport records are saved internally and can be exported as CSV or JSON.</span>
          </div>
        </article>

        <article className="review-panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Review workspace</p>
              <h2>Passport fields</h2>
            </div>
            <span className="review-badge">{result ? saveState : "Waiting for passport"}</span>
          </div>

          <div className="fields-list">
            {(Object.keys(fieldLabels) as Array<keyof ExtractedDocumentFields>).map((fieldName) => {
              const field = result?.fields[fieldName];

              return (
                <label className="field-row" key={fieldName}>
                  <span>{fieldLabels[fieldName]}</span>
                  <input
                    disabled={!result}
                    onChange={(event) => handleFieldChange(fieldName, event.target.value)}
                    value={fieldValues[fieldName]}
                  />
                  <small>{getFieldStatus(field?.source)}</small>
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
