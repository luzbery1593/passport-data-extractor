import { ChangeEvent, useEffect, useRef, useState } from "react";
import { Download, UploadCloud } from "lucide-react";
import "./App.css";
import {
  DocumentExtractionResponse,
  ExtractedDocumentFields,
  extractDocument,
  extractPdfPages,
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

function isPdfFile(file: File) {
  return file.type === "application/pdf" || file.name.toLowerCase().endsWith(".pdf");
}

function App() {
  const [result, setResult] = useState<DocumentExtractionResponse | null>(null);
  const [documents, setDocuments] = useState<DocumentExtractionResponse[]>([]);
  const [fieldValues, setFieldValues] = useState(emptyFieldValues);
  const [isExtracting, setIsExtracting] = useState(false);
  const [saveState, setSaveState] = useState("Ready");
  const [errorMessage, setErrorMessage] = useState("");
  const [batchSummary, setBatchSummary] = useState("");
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
    setBatchSummary("");
    setErrorMessage("");
    setIsExtracting(true);
    setSaveState("Processing");

    try {
      if (isPdfFile(file)) {
        const response = await extractPdfPages(file);
        const pageResults = response.results.map((pageResult) => pageResult.result);

        setDocuments((currentDocuments) => [...pageResults, ...currentDocuments]);

        if (pageResults[0]) {
          setResult(pageResults[0]);
          syncFields(pageResults[0]);
        }

        setBatchSummary(
          `${response.processed} of ${response.total_pages} passport page${
            response.total_pages === 1 ? "" : "s"
          } processed`,
        );
      } else {
        const response = await extractDocument(file);
        setResult(response);
        syncFields(response);
        setDocuments((currentDocuments) => [response, ...currentDocuments]);
        setBatchSummary("1 passport image processed");
      }

      setSaveState("Saved");
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Unexpected extraction error.");
      setSaveState("Error");
    } finally {
      setIsExtracting(false);
      event.target.value = "";
    }
  }

  function handleFieldChange(fieldName: keyof ExtractedDocumentFields, value: string) {
    hasUserEditedFields.current = true;
    setFieldValues((currentValues) => ({
      ...currentValues,
      [fieldName]: value,
    }));
  }

  function handleDocumentSelect(document: DocumentExtractionResponse) {
    setResult(document);
    setErrorMessage("");
    setSaveState(document.status === "reviewed" ? "Saved" : "Ready");
    syncFields(document);
  }

  return (
    <main className="app-shell">
      <section className="topbar">
        <div>
          <p className="eyebrow">Passport OCR processing</p>
          <h1>Passport Data Extractor</h1>
          <p className="subtitle">
            Extract and review passport data from images, scans, and multi-page PDFs.
          </p>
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
            <p>Single images, scanned PDFs, or multi-page passport PDFs</p>
            <span className="upload-button">{isExtracting ? "Reading file" : "Choose file"}</span>
            <input
              accept=".pdf,.jpg,.jpeg,.png,.tif,.tiff,.bmp,.webp,.heic,.heif"
              disabled={isExtracting}
              onChange={handleFileChange}
              type="file"
            />
          </label>

          {errorMessage ? <p className="error-message">{errorMessage}</p> : null}
          {batchSummary ? <p className="success-message">{batchSummary}</p> : null}

          <div className="record-note">
            <strong>Automatic record keeping</strong>
            <span>
              Each passport page is saved as an individual record and can be exported as CSV or JSON.
            </span>
          </div>

          {documents.length ? (
            <div className="document-list">
              <p className="eyebrow">Recent records</p>
              {documents.slice(0, 6).map((document) => (
                <button
                  className={`document-list-item ${
                    result?.document_id === document.document_id ? "document-list-item-active" : ""
                  }`}
                  key={document.document_id}
                  onClick={() => handleDocumentSelect(document)}
                  type="button"
                >
                  <span>{document.filename}</span>
                  <small>{document.fields.document_number.value ?? "Pending passport number"}</small>
                </button>
              ))}
            </div>
          ) : null}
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
