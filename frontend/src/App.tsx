import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity, AlertCircle, ArrowDownToLine, CheckCircle2, ClipboardCheck,
  Clock3, Database, FileImage, FileText, FolderOpen, LoaderCircle,
  RefreshCw, Search, ShieldCheck, Sparkles, UploadCloud, XCircle,
} from "lucide-react";
import "./App.css";

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

type Evidence = {
  id: string;
  technician_name: string;
  equipment_id: string;
  description?: string;
  original_filename: string;
  file_type: string;
  file_size: number;
  uploaded_at?: string;
  review_status?: string;
  verification_status?: string;
};

type Citation = {
  chunk_id: string;
  source: string;
  section_title?: string | null;
  page_number?: number | null;
};

type Assessment = {
  requirement_id: string;
  title: string;
  status: "supported" | "missing" | "unclear" | "contradictory" | "not_applicable";
  reasoning: string;
  evidence_reference?: string | null;
  suggested_action: string;
  manual_context_status?: string;
  manual_citations?: Citation[];
};

type Report = {
  evidence_id: string;
  overall_summary: string;
  assessments: Assessment[];
  human_review_required: boolean;
};

type ReviewDecision = {
  evidence_id: string;
  reviewer_name: string;
  decision: "approved" | "rejected";
  reason?: string | null;
  created_at: string;
};

type Notice = { kind: "success" | "error" | "info"; message: string };

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, options);
  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const detail = typeof data.detail === "string"
      ? data.detail
      : "The request failed.";
    throw new Error(detail);
  }

  return data as T;
}

function statusClass(status?: string) {
  return (status || "unknown").toLowerCase().replaceAll("_", "-");
}

function StatusPill({ status }: { status?: string }) {
  const value = status || "Not started";

  return (
    <span className={`status-pill ${statusClass(status)}`}>
      {value.replaceAll("_", " ")}
    </span>
  );
}

function formatBytes(bytes: number) {
  if (!bytes) return "—";
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function App() {
  const [evidence, setEvidence] = useState<Evidence[]>([]);
  const [selected, setSelected] = useState<Evidence | null>(null);
  const [report, setReport] = useState<Report | null>(null);
  const [reviewDecision, setReviewDecision] = useState<ReviewDecision | null>(null);

  const [page, setPage] = useState<"dashboard" | "evidence" | "reports">("dashboard");
  const [search, setSearch] = useState("");
  const [loadingList, setLoadingList] = useState(false);
  const [busyAction, setBusyAction] = useState("");
  const [notice, setNotice] = useState<Notice | null>(null);

  const [technician, setTechnician] = useState("");
  const [equipment, setEquipment] = useState("");
  const [description, setDescription] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);

  const [reviewerName, setReviewerName] = useState("");
  const [reviewReason, setReviewReason] = useState("");
  const [submittingReview, setSubmittingReview] = useState(false);

  const showNotice = (kind: Notice["kind"], message: string) => {
    setNotice({ kind, message });
    window.setTimeout(() => setNotice(null), 6000);
  };

  const loadEvidence = useCallback(async () => {
    setLoadingList(true);

    try {
      const data = await request<{ evidence?: Evidence[] }>(
        "/api/v1/evidence/?limit=100"
      );

      setEvidence(data.evidence || []);
    } catch (error) {
      showNotice(
        "error",
        error instanceof Error ? error.message : "Could not load evidence."
      );
    } finally {
      setLoadingList(false);
    }
  }, []);

  useEffect(() => {
    void loadEvidence();
  }, [loadEvidence]);

  const loadReviewDecision = async (evidenceId: string) => {
    setReviewDecision(null);

    try {
      const response = await fetch(
        `${API_BASE}/api/v1/evidence/${evidenceId}/review-decision`
      );

      if (response.status === 404) {
        return null;
      }

      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Could not load manager decision."
        );
      }

      const decision = data as ReviewDecision;
      setReviewDecision(decision);

      return decision;
    } catch (error) {
      showNotice(
        "error",
        error instanceof Error
          ? error.message
          : "Could not retrieve manager decision."
      );

      return null;
    }
  };

  const filteredEvidence = useMemo(() => {
    const term = search.trim().toLowerCase();

    if (!term) return evidence;

    return evidence.filter((item) =>
      [
        item.equipment_id,
        item.technician_name,
        item.original_filename,
        item.description,
      ].some((value) => value?.toLowerCase().includes(term))
    );
  }, [evidence, search]);

  const imageCount = evidence.filter(
    (item) => item.file_type.startsWith("image/")
  ).length;

  const verifiedCount = evidence.filter(
    (item) => item.verification_status === "completed"
  ).length;

  const pendingCount = evidence.filter(
    (item) => item.review_status === "pending_human_review"
  ).length;

  const approvedCount = evidence.filter(
    (item) => item.review_status === "approved"
  ).length;

  const rejectedCount = evidence.filter(
    (item) => item.review_status === "rejected"
  ).length;

  async function uploadEvidence(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!file || !technician.trim() || !equipment.trim()) {
      showNotice(
        "error",
        "Technician name, equipment ID and a file are required."
      );
      return;
    }

    const form = new FormData();
    form.append("technician_name", technician.trim());
    form.append("equipment_id", equipment.trim());
    form.append("description", description.trim());
    form.append("file", file);

    setUploading(true);

    try {
      const result = await request<{
        evidence_id?: string;
        id?: string;
      }>("/api/v1/evidence/upload", {
        method: "POST",
        body: form,
      });

      showNotice(
        "success",
        `Evidence uploaded successfully. ID: ${result.evidence_id || result.id || "saved"}`
      );

      setTechnician("");
      setEquipment("");
      setDescription("");
      setFile(null);

      const input = document.getElementById(
        "evidence-file"
      ) as HTMLInputElement | null;

      if (input) input.value = "";

      await loadEvidence();
    } catch (error) {
      showNotice(
        "error",
        error instanceof Error ? error.message : "Upload failed."
      );
    } finally {
      setUploading(false);
    }
  }

  async function runImageAnalysis(item: Evidence) {
    setBusyAction(`${item.id}-analysis`);
    setSelected(item);
    setReport(null);
    setReviewDecision(null);

    try {
      await request(
        `/api/v1/evidence/${item.id}/analyze-image`,
        { method: "POST" }
      );

      showNotice(
        "success",
        "Gemini image analysis completed and saved."
      );

      await loadEvidence();
    } catch (error) {
      showNotice(
        "error",
        error instanceof Error ? error.message : "Image analysis failed."
      );
    } finally {
      setBusyAction("");
    }
  }

  async function runPdfExtraction(item: Evidence) {
    setBusyAction(`${item.id}-extract`);
    setSelected(item);

    try {
      const result = await request<{
        extraction?: {
          full_text?: string;
          total_pages?: number;
        };
      }>(`/api/v1/evidence/${item.id}/structured-extract`);

      const extracted = result.extraction?.full_text;

      showNotice(
        "success",
        extracted
          ? "PDF structured extraction completed."
          : "PDF extraction endpoint responded successfully."
      );
    } catch (error) {
      showNotice(
        "error",
        error instanceof Error ? error.message : "PDF extraction failed."
      );
    } finally {
      setBusyAction("");
    }
  }

  async function runVerification(item: Evidence) {
    setBusyAction(`${item.id}-verify`);
    setSelected(item);
    setReviewDecision(null);

    try {
      const result = await request<{
        verification_report?: Report;
      }>(
        `/api/v1/evidence/${item.id}/verify-requirements`,
        { method: "POST" }
      );

      setReport(result.verification_report || null);
      setPage("reports");

      showNotice(
        "success",
        "Requirement verification completed. Manager review is still required."
      );

      await loadEvidence();
      await loadReviewDecision(item.id);
    } catch (error) {
      showNotice(
        "error",
        error instanceof Error ? error.message : "Verification failed."
      );
    } finally {
      setBusyAction("");
    }
  }

  async function loadReport(item: Evidence) {
    setBusyAction(`${item.id}-report`);
    setSelected(item);
    setReport(null);
    setReviewDecision(null);

    try {
      const result = await request<{
        verification_report?: Report;
      }>(
        `/api/v1/evidence/${item.id}/verification-report`
      );

      setReport(result.verification_report || null);
      setPage("reports");

      await loadReviewDecision(item.id);
    } catch (error) {
      showNotice(
        "error",
        error instanceof Error ? error.message : "Could not retrieve report."
      );
    } finally {
      setBusyAction("");
    }
  }

  async function submitManagerReview(
    decision: "approved" | "rejected"
  ) {
    if (!selected || !report) {
      showNotice("error", "Open a verification report before reviewing.");
      return;
    }

    if (!reviewerName.trim()) {
      showNotice("error", "Please enter the manager's name.");
      return;
    }

    if (decision === "rejected" && !reviewReason.trim()) {
      showNotice(
        "error",
        "A rejection reason is required."
      );
      return;
    }

    setSubmittingReview(true);

    try {
      const savedDecision = await request<ReviewDecision>(
        `/api/v1/evidence/${selected.id}/review`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            reviewer_name: reviewerName.trim(),
            decision,
            reason: reviewReason.trim() || null,
          }),
        }
      );

      setReviewDecision(savedDecision);

      setSelected((previous) =>
        previous
          ? { ...previous, review_status: savedDecision.decision }
          : previous
      );

      setEvidence((previous) =>
        previous.map((item) =>
          item.id === selected.id
            ? { ...item, review_status: savedDecision.decision }
            : item
        )
      );

      setReviewReason("");

      showNotice(
        "success",
        `Manager decision saved: ${savedDecision.decision.toUpperCase()}`
      );

      await loadEvidence();
    } catch (error) {
      showNotice(
        "error",
        error instanceof Error
          ? error.message
          : "Could not save manager decision."
      );

      // If the server saved the decision but the response was interrupted,
      // retrieve it instead of asking the manager to submit again.
      await loadReviewDecision(selected.id);
      await loadEvidence();
    } finally {
      setSubmittingReview(false);
    }
  }

  async function openEvidence(item: Evidence) {
    setSelected(item);
    setReport(null);
    setReviewDecision(null);

    window.open(
      `${API_BASE}/api/v1/evidence/${item.id}/view`,
      "_blank",
      "noopener,noreferrer"
    );
  }

  const assessments = report?.assessments || [];

  const countStatus = (status: string) =>
    assessments.filter((assessment) => assessment.status === status).length;

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">
            <ShieldCheck size={23} />
          </div>
          <div>
            <strong>FieldProof</strong>
            <span>FIELD OPERATIONS AI</span>
          </div>
        </div>

        <div className="workspace-label">WORKSPACE</div>

        <nav className="nav-menu">
          <button
            className={page === "dashboard" ? "nav-item active" : "nav-item"}
            onClick={() => setPage("dashboard")}
          >
            <Activity size={18} /> Dashboard
          </button>

          <button
            className={page === "evidence" ? "nav-item active" : "nav-item"}
            onClick={() => setPage("evidence")}
          >
            <FolderOpen size={18} /> Evidence records
          </button>

          <button
            className={page === "reports" ? "nav-item active" : "nav-item"}
            onClick={() => setPage("reports")}
          >
            <ClipboardCheck size={18} /> Verification reports
          </button>
        </nav>

        <div className="sidebar-bottom">
          <div className="system-status">
            <span className="live-dot" /> API connection configured
          </div>

          <div className="sidebar-note">
            AI-assisted inspection evidence review. Final decisions remain
            with the inspection manager.
          </div>

          <a
            className="sidebar-note"
            href={`${API_BASE}/lab-report`}
            target="_blank"
            rel="noreferrer"
            style={{ display: "block", textDecoration: "none" }}
          >
            Public home lab report
          </a>

          <span className="version">FIELDPROOF MVP · 1.0</span>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb">
            SunGrid Energy <span>/</span>{" "}
            {page === "dashboard"
              ? "Overview"
              : page === "evidence"
                ? "Evidence records"
                : "Verification reports"}
          </div>

          <button
            className="icon-button"
            onClick={() => void loadEvidence()}
            title="Refresh evidence"
          >
            <RefreshCw size={17} />
          </button>
        </header>

        <div className="content">
          {notice && (
            <div className={`notice ${notice.kind}`}>
              <span>
                {notice.kind === "success"
                  ? <CheckCircle2 size={18} />
                  : <AlertCircle size={18} />}
              </span>

              {notice.message}

              <button onClick={() => setNotice(null)}>
                <XCircle size={16} />
              </button>
            </div>
          )}

          {page === "dashboard" && (
            <>
              <section className="page-heading">
                <div>
                  <div className="eyebrow">INSPECTION INTELLIGENCE</div>
                  <h1>Operations overview</h1>
                  <p>
                    Monitor field evidence, AI analysis and inspection verification.
                  </p>
                </div>

                <button
                  className="primary-button"
                  onClick={() =>
                    document.getElementById("upload-panel")?.scrollIntoView({
                      behavior: "smooth",
                    })
                  }
                >
                  <UploadCloud size={17} /> Upload evidence
                </button>
              </section>

              <section className="stats-grid">
                <div className="stat-card">
                  <div className="stat-icon blue"><Database size={19} /></div>
                  <span>Total evidence</span>
                  <strong>{evidence.length}</strong>
                  <small>Records in database</small>
                </div>

                <div className="stat-card">
                  <div className="stat-icon violet"><FileImage size={19} /></div>
                  <span>Image submissions</span>
                  <strong>{imageCount}</strong>
                  <small>Eligible for visual AI analysis</small>
                </div>

                <div className="stat-card">
                  <div className="stat-icon green"><ClipboardCheck size={19} /></div>
                  <span>Verified reports</span>
                  <strong>{verifiedCount}</strong>
                  <small>Requirement checks completed</small>
                </div>

                <div className="stat-card">
                  <div className="stat-icon amber"><Clock3 size={19} /></div>
                  <span>Awaiting review</span>
                  <strong>{pendingCount}</strong>
                  <small>Human review status</small>
                </div>
              </section>

              <section
                className="stats-grid"
                style={{ marginTop: 16 }}
              >
                <div className="stat-card">
                  <div className="stat-icon green"><CheckCircle2 size={19} /></div>
                  <span>Approved</span>
                  <strong>{approvedCount}</strong>
                  <small>Manager-approved records</small>
                </div>

                <div className="stat-card">
                  <div className="stat-icon amber"><XCircle size={19} /></div>
                  <span>Rejected</span>
                  <strong>{rejectedCount}</strong>
                  <small>Records requiring further action</small>
                </div>
              </section>

              <section className="dashboard-grid">
                <div className="panel upload-panel" id="upload-panel">
                  <div className="panel-heading">
                    <div>
                      <h2>Submit inspection evidence</h2>
                      <p>Upload a field photo or inspection PDF.</p>
                    </div>
                    <UploadCloud size={21} />
                  </div>

                  <form onSubmit={uploadEvidence} className="upload-form">
                    <label>
                      Technician name
                      <input
                        value={technician}
                        onChange={(e) => setTechnician(e.target.value)}
                        placeholder="e.g. Rahul Sharma"
                        required
                      />
                    </label>

                    <label>
                      Equipment ID
                      <input
                        value={equipment}
                        onChange={(e) => setEquipment(e.target.value)}
                        placeholder="e.g. SOLAR-001"
                        required
                      />
                    </label>

                    <label>
                      Inspection description
                      <textarea
                        value={description}
                        onChange={(e) => setDescription(e.target.value)}
                        placeholder="Describe the inspection or observation..."
                        rows={3}
                      />
                    </label>

                    <label className="file-drop" htmlFor="evidence-file">
                      <UploadCloud size={25} />
                      <strong>{file ? file.name : "Choose evidence file"}</strong>
                      <span>
                        {file
                          ? formatBytes(file.size)
                          : "PDF, JPG, PNG or WEBP · Maximum 10 MB"}
                      </span>
                      <input
                        id="evidence-file"
                        type="file"
                        accept=".pdf,.jpg,.jpeg,.png,.webp,application/pdf,image/jpeg,image/png,image/webp"
                        onChange={(e) =>
                          setFile(e.target.files?.[0] || null)
                        }
                      />
                    </label>

                    <button
                      className="primary-button full-width"
                      type="submit"
                      disabled={uploading}
                    >
                      {uploading
                        ? <><LoaderCircle className="spin" size={17} /> Uploading...</>
                        : <><UploadCloud size={17} /> Submit evidence</>}
                    </button>
                  </form>
                </div>

                <div className="panel workflow-panel">
                  <div className="panel-heading">
                    <div>
                      <h2>Verification workflow</h2>
                      <p>How FieldProof processes submissions.</p>
                    </div>
                    <Sparkles size={21} />
                  </div>

                  <div className="workflow-step">
                    <span className="step-number">01</span>
                    <div>
                      <strong>Evidence intake</strong>
                      <p>Validate and store technician submissions.</p>
                    </div>
                  </div>

                  <div className="workflow-step">
                    <span className="step-number">02</span>
                    <div>
                      <strong>AI evidence analysis</strong>
                      <p>Gemini describes visible image observations.</p>
                    </div>
                  </div>

                  <div className="workflow-step">
                    <span className="step-number">03</span>
                    <div>
                      <strong>RAG requirement verification</strong>
                      <p>Retrieve manual context and assess requirements.</p>
                    </div>
                  </div>

                  <div className="workflow-step">
                    <span className="step-number">04</span>
                    <div>
                      <strong>Manager review</strong>
                      <p>A human reviews findings before a final decision.</p>
                    </div>
                  </div>

                  <div className="workflow-note">
                    <ShieldCheck size={17} />
                    <span>
                      AI findings are advisory. FieldProof does not independently
                      certify physical equipment safety.
                    </span>
                  </div>
                </div>
              </section>
            </>
          )}

          {(page === "evidence" || page === "dashboard") && (
            <section className="panel records-panel">
              <div className="panel-heading records-heading">
                <div>
                  <h2>Recent evidence</h2>
                  <p>Uploaded inspection files and processing status.</p>
                </div>

                <div className="record-tools">
                  <div className="search-box">
                    <Search size={16} />
                    <input
                      value={search}
                      onChange={(e) => setSearch(e.target.value)}
                      placeholder="Search equipment, technician..."
                    />
                  </div>

                  <button
                    className="secondary-button"
                    onClick={() => void loadEvidence()}
                  >
                    <RefreshCw size={15} /> Refresh
                  </button>
                </div>
              </div>

              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Evidence file</th>
                      <th>Equipment</th>
                      <th>Technician</th>
                      <th>Uploaded</th>
                      <th>Manager review</th>
                      <th>Verification</th>
                      <th>Actions</th>
                    </tr>
                  </thead>

                  <tbody>
                    {loadingList ? (
                      <tr>
                        <td colSpan={7} className="empty-cell">
                          <LoaderCircle className="spin" size={20} />
                          Loading evidence...
                        </td>
                      </tr>
                    ) : filteredEvidence.length === 0 ? (
                      <tr>
                        <td colSpan={7} className="empty-cell">
                          <FolderOpen size={22} />
                          No evidence records found.
                        </td>
                      </tr>
                    ) : (
                      filteredEvidence.map((item) => (
                        <tr key={item.id}>
                          <td>
                            <div className="file-cell">
                              {item.file_type === "application/pdf"
                                ? <FileText size={18} />
                                : <FileImage size={18} />}

                              <div>
                                <strong>{item.original_filename}</strong>
                                <small>{formatBytes(item.file_size)}</small>
                              </div>
                            </div>
                          </td>

                          <td><strong>{item.equipment_id}</strong></td>
                          <td>{item.technician_name}</td>

                          <td>
                            {item.uploaded_at
                              ? new Date(item.uploaded_at).toLocaleDateString()
                              : "—"}
                          </td>

                          <td><StatusPill status={item.review_status} /></td>
                          <td><StatusPill status={item.verification_status} /></td>

                          <td>
                            <div className="action-buttons">
                              <button
                                title="View file"
                                onClick={() => void openEvidence(item)}
                              >
                                <ArrowDownToLine size={15} />
                              </button>

                              {item.file_type.startsWith("image/") && (
                                <button
                                  title="Run AI image analysis"
                                  disabled={!!busyAction}
                                  onClick={() => void runImageAnalysis(item)}
                                >
                                  {busyAction === `${item.id}-analysis`
                                    ? <LoaderCircle className="spin" size={15} />
                                    : <Sparkles size={15} />}
                                </button>
                              )}

                              {item.file_type === "application/pdf" && (
                                <button
                                  title="Extract PDF text"
                                  disabled={!!busyAction}
                                  onClick={() => void runPdfExtraction(item)}
                                >
                                  {busyAction === `${item.id}-extract`
                                    ? <LoaderCircle className="spin" size={15} />
                                    : <FileText size={15} />}
                                </button>
                              )}

                              {item.review_status === "pending_human_review" && (
                                <button
                                  title="Verify requirements"
                                  disabled={!!busyAction}
                                  onClick={() => void runVerification(item)}
                                >
                                  {busyAction === `${item.id}-verify`
                                    ? <LoaderCircle className="spin" size={15} />
                                    : <ClipboardCheck size={15} />}
                                </button>
                              )}

                              {item.verification_status === "completed" && (
                                <button
                                  title="View verification report and manager decision"
                                  disabled={!!busyAction}
                                  onClick={() => void loadReport(item)}
                                >
                                  <Search size={15} />
                                </button>
                              )}
                            </div>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>

              <div className="table-footer">
                Showing {filteredEvidence.length} of {evidence.length} records
                <span>Actions may take a few seconds while AI services respond.</span>
              </div>
            </section>
          )}

          {page === "reports" && (
            <section className="panel report-panel">
              <div className="panel-heading">
                <div>
                  <div className="eyebrow">AI-ASSISTED INSPECTION</div>
                  <h2>Verification report</h2>
                  <p>
                    Requirement-level findings, supporting manual citations
                    and recommended actions.
                  </p>
                </div>
                <ClipboardCheck size={23} />
              </div>

              {!report ? (
                <div className="report-empty">
                  <ClipboardCheck size={38} />
                  <h3>No report selected</h3>
                  <p>
                    Open Evidence records and select a completed verification report.
                  </p>
                  <button
                    className="secondary-button"
                    onClick={() => setPage("evidence")}
                  >
                    Go to evidence records
                  </button>
                </div>
              ) : (
                <>
                  <div className="report-meta">
                    <div>
                      <span>Evidence ID</span>
                      <strong>{report.evidence_id}</strong>
                    </div>

                    <div>
                      <span>Equipment</span>
                      <strong>{selected?.equipment_id || "—"}</strong>
                    </div>

                    <div>
                      <span>File</span>
                      <strong>{selected?.original_filename || "—"}</strong>
                    </div>

                    <div>
                      <span>Manager review</span>
                      <StatusPill
                        status={reviewDecision?.decision || selected?.review_status}
                      />
                    </div>
                  </div>

                  {reviewDecision ? (
                    <div
                      className="human-review-banner"
                      style={{
                        borderLeft: `4px solid ${reviewDecision.decision === "approved" ? "#16a34a" : "#dc2626"}`,
                        marginBottom: 20,
                      }}
                    >
                      {reviewDecision.decision === "approved"
                        ? <CheckCircle2 size={21} />
                        : <XCircle size={21} />}

                      <div style={{ width: "100%" }}>
                        <strong>
                          Manager decision: {reviewDecision.decision.toUpperCase()}
                        </strong>

                        <p>
                          Reviewed by <strong>{reviewDecision.reviewer_name}</strong>
                        </p>

                        <p>
                          Date: {new Date(reviewDecision.created_at).toLocaleString()}
                        </p>

                        {reviewDecision.reason && (
                          <p>
                            <strong>Manager's reason:</strong>{" "}
                            {reviewDecision.reason}
                          </p>
                        )}

                        <p>
                          This is the recorded manager decision. The AI report
                          remains an advisory assessment.
                        </p>
                      </div>
                    </div>
                  ) : (
                    <div className="human-review-banner" style={{ marginBottom: 20 }}>
                      <ShieldCheck size={21} />
                      <div>
                        <strong>Manager review pending</strong>
                        <p>
                          This report has not yet received a final manager decision.
                        </p>
                      </div>
                    </div>
                  )}

                  <div className="report-summary">
                    <Sparkles size={19} />
                    <div>
                      <strong>Overall AI summary</strong>
                      <p>{report.overall_summary}</p>
                    </div>
                  </div>

                  <div className="report-counts">
                    {(
                      [
                        "supported",
                        "missing",
                        "unclear",
                        "contradictory",
                        "not_applicable",
                      ] as const
                    ).map((status) => (
                      <div key={status}>
                        <strong>{countStatus(status)}</strong>
                        <span>{status.replaceAll("_", " ")}</span>
                      </div>
                    ))}
                  </div>

                  <div className="assessment-list">
                    {assessments.map((assessment) => (
                      <article
                        className="assessment-card"
                        key={assessment.requirement_id}
                      >
                        <div className="assessment-top">
                          <div>
                            <span className="requirement-id">
                              {assessment.requirement_id}
                            </span>
                            <h3>{assessment.title}</h3>
                          </div>

                          <StatusPill status={assessment.status} />
                        </div>

                        <div className="assessment-section">
                          <strong>AI reasoning</strong>
                          <p>{assessment.reasoning}</p>
                        </div>

                        <div className="assessment-section">
                          <strong>Suggested action</strong>
                          <p>{assessment.suggested_action}</p>
                        </div>

                        <div className="assessment-section">
                          <strong>Manual context</strong>
                          <p>
                            {assessment.manual_context_status === "available"
                              ? "Relevant manual context retrieved."
                              : "Insufficient manual context was retrieved for this requirement."}
                          </p>
                        </div>

                        {assessment.manual_citations?.length ? (
                          <div className="citation-list">
                            <strong>Source citations</strong>

                            {assessment.manual_citations.map((citation) => (
                              <div className="citation" key={citation.chunk_id}>
                                <FileText size={15} />
                                <span>
                                  <b>{citation.source}</b>
                                  {citation.section_title
                                    ? ` · ${citation.section_title}`
                                    : ""}
                                  {citation.page_number
                                    ? ` · Page ${citation.page_number}`
                                    : ""}
                                  <small>Chunk: {citation.chunk_id}</small>
                                </span>
                              </div>
                            ))}
                          </div>
                        ) : (
                          <div className="no-citations">
                            No manual citations attached to this assessment.
                          </div>
                        )}
                      </article>
                    ))}
                  </div>

                  {!reviewDecision && (
                    <div
                      className="panel"
                      style={{
                        padding: 22,
                        marginTop: 24,
                        border: "1px solid var(--border-color, #e5e7eb)",
                      }}
                    >
                      <div className="panel-heading">
                        <div>
                          <h2>Inspection manager review</h2>
                          <p>
                            Review the AI findings and record your final decision.
                          </p>
                        </div>
                        <ShieldCheck size={22} />
                      </div>

                      <div style={{ display: "grid", gap: 14 }}>
                        <label style={{ display: "grid", gap: 7 }}>
                          <strong>Manager name</strong>
                          <input
                            value={reviewerName}
                            onChange={(event) =>
                              setReviewerName(event.target.value)
                            }
                            placeholder="Enter manager name"
                            disabled={submittingReview}
                            style={{
                              width: "100%",
                              padding: 12,
                              border: "1px solid #d1d5db",
                              borderRadius: 8,
                              font: "inherit",
                              boxSizing: "border-box",
                            }}
                          />
                        </label>

                        <label style={{ display: "grid", gap: 7 }}>
                          <strong>Review reason / comments</strong>
                          <textarea
                            value={reviewReason}
                            onChange={(event) =>
                              setReviewReason(event.target.value)
                            }
                            placeholder="Enter review comments. Required when rejecting."
                            rows={4}
                            disabled={submittingReview}
                            style={{
                              width: "100%",
                              padding: 12,
                              border: "1px solid #d1d5db",
                              borderRadius: 8,
                              font: "inherit",
                              resize: "vertical",
                              boxSizing: "border-box",
                            }}
                          />
                        </label>

                        <div
                          style={{
                            display: "flex",
                            gap: 12,
                            flexWrap: "wrap",
                          }}
                        >
                          <button
                            className="primary-button"
                            type="button"
                            disabled={submittingReview || !reviewerName.trim()}
                            onClick={() => void submitManagerReview("approved")}
                            style={{
                              background: "#15803d",
                              borderColor: "#15803d",
                            }}
                          >
                            {submittingReview
                              ? <LoaderCircle className="spin" size={17} />
                              : <CheckCircle2 size={17} />}
                            Approve report
                          </button>

                          <button
                            className="secondary-button"
                            type="button"
                            disabled={
                              submittingReview ||
                              !reviewerName.trim() ||
                              !reviewReason.trim()
                            }
                            onClick={() => void submitManagerReview("rejected")}
                            style={{
                              color: "#b91c1c",
                              borderColor: "#dc2626",
                            }}
                          >
                            {submittingReview
                              ? <LoaderCircle className="spin" size={17} />
                              : <XCircle size={17} />}
                            Reject report
                          </button>
                        </div>

                        <p style={{ fontSize: 13, opacity: 0.75 }}>
                          A rejection requires a reason. A final decision
                          cannot be changed through this screen.
                        </p>
                      </div>
                    </div>
                  )}

                  <div className="human-review-banner" style={{ marginTop: 20 }}>
                    <ShieldCheck size={21} />
                    <div>
                      <strong>Human authority and AI limitations</strong>
                      <p>
                        AI findings are advisory. The manager's decision is
                        recorded separately and does not mean that AI has
                        independently certified the physical equipment.
                      </p>
                    </div>
                  </div>
                </>
              )}
            </section>
          )}
        </div>
      </main>
    </div>
  );
}

export default App;
