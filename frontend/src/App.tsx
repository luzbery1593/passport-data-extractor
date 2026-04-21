import { FileCheck2, FileSearch, ShieldCheck, UploadCloud } from "lucide-react";
import "./App.css";

const extractedFields = [
  {
    label: "Full name",
    value: "Luisa Bernardita Zambrano Rodriguez",
    confidence: "90%",
    source: "MRZ",
  },
  {
    label: "Document number",
    value: "B00700768",
    confidence: "92%",
    source: "MRZ",
  },
  {
    label: "Date of birth",
    value: "1993-04-15",
    confidence: "88%",
    source: "MRZ",
  },
  {
    label: "Nationality",
    value: "Ecuadorian",
    confidence: "86%",
    source: "MRZ",
  },
  {
    label: "Expiration date",
    value: "2035-04-25",
    confidence: "88%",
    source: "MRZ",
  },
];

function App() {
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
            <strong>PDF OCR fallback</strong>
          </div>
        </article>

        <article className="metric-card">
          <FileCheck2 size={22} />
          <div>
            <span>Detected document</span>
            <strong>Passport</strong>
          </div>
        </article>

        <article className="metric-card">
          <ShieldCheck size={22} />
          <div>
            <span>Review status</span>
            <strong>Needs review</strong>
          </div>
        </article>
      </section>

      <section className="workspace-grid">
        <article className="upload-panel">
          <div className="upload-box">
            <UploadCloud size={40} />
            <h2>Upload a document</h2>
            <p>PDF, JPG, PNG, TIFF, BMP, WEBP, HEIC or HEIF</p>
            <button type="button">Choose file</button>
          </div>

          <div className="document-preview">
            <div className="preview-header">
              <span>Current file</span>
              <strong>PASSPORT.pdf</strong>
            </div>
            <div className="preview-body">
              <p>P&lt;ECUZAMBRANO&lt;RODRIGUEZ&lt;&lt;LUISA&lt;BERNARDITA&lt;&lt;&lt;</p>
              <p>B00700768&lt;7ECU9304158F3504255...</p>
            </div>
          </div>
        </article>

        <article className="review-panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Structured data</p>
              <h2>Review extracted fields</h2>
            </div>
            <button className="secondary-button" type="button">
              Save review
            </button>
          </div>

          <div className="fields-list">
            {extractedFields.map((field) => (
              <label className="field-row" key={field.label}>
                <span>{field.label}</span>
                <input defaultValue={field.value} />
                <small>
                  {field.confidence} confidence · {field.source}
                </small>
              </label>
            ))}
          </div>
        </article>
      </section>
    </main>
  );
}

export default App;
