import { useEffect, useMemo, useState, type FormEvent } from "react";

const API_BASE =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/+$/, "") ??
  "";

interface DefaultsResponse {
  profile_path: string;
  profile_exists: boolean;
  jd_path: string;
  jd_text: string;
  recent_years: number;
  max_skills: number;
  include_empty_roles: boolean;
}

interface GenerateResponse {
  applicant_name?: string;
  resume_filename?: string;
  cover_letter_filename?: string;
  resume_url?: string;
  cover_letter_url?: string;
  jd_saved?: boolean | string;
  [key: string]: unknown;
}

type NavTab = "builder" | "tracker" | "profile";

interface TrackerItem {
  id: string;
  job_title: string;
  company: string;
  created_at: string;
  resume_filename?: string;
  cover_letter_filename?: string;
}

const TRACKER_KEY = "draftordeal_tracker_v1";

function extractFilename(raw?: string): string | null {
  if (!raw) return null;
  const parts = raw.split(/[/\\]/);
  return parts[parts.length - 1] || null;
}

export function App() {
  const [activeTab, setActiveTab] = useState<NavTab>("builder");
  const [defaults, setDefaults] = useState<DefaultsResponse | null>(null);
  const [loadingDefaults, setLoadingDefaults] = useState(true);
  const [apiOnline, setApiOnline] = useState(false);

  // 3-field quick generator + optional summary
  const [jobTitle, setJobTitle] = useState("");
  const [company, setCompany] = useState("");
  const [jdText, setJdText] = useState("");
  const [summary, setSummary] = useState("");

  // Optional overrides (hidden under Advanced)
  const [useAdvanced, setUseAdvanced] = useState(false);
  const [recentYears, setRecentYears] = useState(8);
  const [maxSkills, setMaxSkills] = useState(16);
  const [includeEmptyRoles, setIncludeEmptyRoles] = useState(false);
  const [saveJdToScratch, setSaveJdToScratch] = useState(false);

  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<GenerateResponse | null>(null);
  const [showRawJson, setShowRawJson] = useState(false);

  const [trackerItems, setTrackerItems] = useState<TrackerItem[]>(() => {
    try {
      const saved = localStorage.getItem(TRACKER_KEY);
      return saved ? (JSON.parse(saved) as TrackerItem[]) : [];
    } catch {
      return [];
    }
  });

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const res = await fetch(`${API_BASE}/api/defaults`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = (await res.json()) as DefaultsResponse;
        if (!active) return;
        setDefaults(data);
        setApiOnline(true);
        if (typeof data.recent_years === "number") setRecentYears(data.recent_years);
        if (typeof data.max_skills === "number") setMaxSkills(data.max_skills);
      } catch (err) {
        if (!active) return;
        setApiOnline(false);
        setError(err instanceof Error ? err.message : "Failed to load defaults.");
      } finally {
        if (active) setLoadingDefaults(false);
      }
    })();
    return () => {
      active = false;
    };
  }, []);

  const readinessSteps = useMemo(() => {
    const profileReady = Boolean(defaults?.profile_exists);
    const jdReady = jdText.trim().length > 0 && jobTitle.trim().length > 0;
    const outputReady = Boolean(result?.resume_filename || result?.cover_letter_filename);
    return [
      { label: "Profile Ready", done: profileReady },
      { label: "Target & JD Set", done: jdReady },
      { label: "PDFs Generated", done: outputReady },
    ];
  }, [defaults?.profile_exists, jdText, jobTitle, result]);

  const completedCount = readinessSteps.filter((s) => s.done).length;

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setResult(null);

    const cleanTitle = jobTitle.trim();
    const cleanCompany = company.trim();
    if (!cleanTitle) {
      setError("Ilagay ang Job Title bago mag-generate.");
      return;
    }

    setGenerating(true);
    try {
      const payload: Record<string, unknown> = {
        job_title: cleanTitle,
        company: cleanCompany,
        jd_text: jdText,
        summary: summary.trim(),
        include_empty_roles: useAdvanced ? includeEmptyRoles : false,
        save_jd_to_scratch: useAdvanced ? saveJdToScratch : false,
      };
      if (useAdvanced) {
        payload.recent_years = recentYears;
        payload.max_skills = maxSkills;
      }

      const res = await fetch(`${API_BASE}/api/generate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) {
        const txt = await res.text();
        throw new Error(txt || `HTTP ${res.status}`);
      }
      const data = (await res.json()) as GenerateResponse;
      setResult(data);

      const resumeFile = extractFilename(data.resume_filename) ?? extractFilename(data.resume_url);
      const coverFile =
        extractFilename(data.cover_letter_filename) ?? extractFilename(data.cover_letter_url);

      const nextEntry: TrackerItem = {
        id: `${Date.now()}`,
        job_title: cleanTitle,
        company: cleanCompany || "Unspecified",
        created_at: new Date().toLocaleString(),
        resume_filename: resumeFile ?? undefined,
        cover_letter_filename: coverFile ?? undefined,
      };
      setTrackerItems((prev) => {
        const next = [nextEntry, ...prev].slice(0, 25);
        try {
          localStorage.setItem(TRACKER_KEY, JSON.stringify(next));
        } catch {
          // ignore storage quota errors
        }
        return next;
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate documents.");
    } finally {
      setGenerating(false);
    }
  }

  const resumeFile =
    extractFilename(result?.resume_filename) ??
    extractFilename(result?.resume_url) ??
    "john-ronald-santos.pdf";
  const coverFile =
    extractFilename(result?.cover_letter_filename) ??
    extractFilename(result?.cover_letter_url) ??
    "john-ronald-santos-cover-letter.pdf";

  const resumeDownloadUrl =
    result?.resume_url && result.resume_url.startsWith("/")
      ? `${API_BASE}${result.resume_url}`
      : `${API_BASE}/api/download/resume?filename=${encodeURIComponent(resumeFile)}`;
  const coverDownloadUrl =
    result?.cover_letter_url && result.cover_letter_url.startsWith("/")
      ? `${API_BASE}${result.cover_letter_url}`
      : `${API_BASE}/api/download/cover-letter?filename=${encodeURIComponent(coverFile)}`;

  return (
    <div style={styles.shell}>
      <aside style={styles.sidebar}>
        <div style={styles.brandRow}>
          <div style={styles.brandBadge}>DD</div>
          <div>
            <div style={styles.brandName}>DraftOrDeal</div>
            <div style={styles.brandSub}>Careerflow-inspired</div>
          </div>
        </div>

        <nav style={styles.navList}>
          <button
            type="button"
            onClick={() => setActiveTab("builder")}
            style={{ ...styles.navItem, ...(activeTab === "builder" ? styles.navActive : {}) }}
          >
            Resume Builder
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("tracker")}
            style={{ ...styles.navItem, ...(activeTab === "tracker" ? styles.navActive : {}) }}
          >
            Application Log ({trackerItems.length})
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("profile")}
            style={{ ...styles.navItem, ...(activeTab === "profile" ? styles.navActive : {}) }}
          >
            Profile &amp; Paths
          </button>
        </nav>

        <div style={styles.sidebarFooter}>
          <div style={styles.statusLine}>
            <span style={{ ...styles.dot, backgroundColor: apiOnline ? "#16a34a" : "#dc2626" }} />
            <span>API {loadingDefaults ? "checking" : apiOnline ? "Online" : "Offline"}</span>
          </div>
          <div style={styles.sidebarMeta}>
            Profile: <strong>{defaults?.profile_exists ? "READY" : "MISSING"}</strong>
          </div>
        </div>
      </aside>

      <main style={styles.main}>
        <header style={styles.topBar}>
          <div>
            <h1 style={styles.pageTitle}>
              {activeTab === "builder" && "Tailored Resume & Cover Letter"}
              {activeTab === "tracker" && "Generated Applications"}
              {activeTab === "profile" && "Profile & Workspace Status"}
            </h1>
            <p style={styles.pageSubtitle}>
              Zero-hassle workflow: lagay lang ang role, company, at JD—auto-tuned na ang cutoff sa backend.
            </p>
          </div>
          <div style={styles.progressPill}>
            Readiness: <strong>{completedCount}/3</strong>
          </div>
        </header>

        <section style={styles.stepperCard}>
          {readinessSteps.map((step, idx) => (
            <div key={step.label} style={styles.stepItem}>
              <span
                style={{
                  ...styles.stepCircle,
                  backgroundColor: step.done ? "#1d4ed8" : "#e2e8f0",
                  color: step.done ? "#ffffff" : "#475569",
                }}
              >
                {step.done ? "✓" : idx + 1}
              </span>
              <span style={{ fontWeight: step.done ? 600 : 500, color: "#0f172a" }}>{step.label}</span>
            </div>
          ))}
        </section>

        {error && (
          <div style={styles.errorBanner} role="alert">
            {error}
          </div>
        )}

        {activeTab === "builder" && (
          <div style={styles.grid}>
            <form onSubmit={handleSubmit} style={styles.card}>
              <div style={styles.fieldGroup}>
                <label style={styles.label} htmlFor="job-title">
                  Job Title *
                </label>
                <input
                  id="job-title"
                  type="text"
                  value={jobTitle}
                  onChange={(e) => setJobTitle(e.target.value)}
                  placeholder="e.g. Data Analyst"
                  style={styles.input}
                  required
                />
              </div>

              <div style={styles.fieldGroup}>
                <label style={styles.label} htmlFor="company">
                  Company (optional)
                </label>
                <input
                  id="company"
                  type="text"
                  value={company}
                  onChange={(e) => setCompany(e.target.value)}
                  placeholder="e.g. TOPBOND PHILIPPINES INC."
                  style={styles.input}
                />
              </div>

              <div style={styles.fieldGroup}>
                <div style={styles.jdHeader}>
                  <label style={styles.label} htmlFor="jd-text">
                    Job Description
                  </label>
                  <div style={styles.btnRow}>
                    <button
                      type="button"
                      disabled={!defaults?.jd_text}
                      onClick={() => setJdText(defaults?.jd_text ?? "")}
                      style={styles.ghostBtn}
                    >
                      Load Default JD
                    </button>
                    <button
                      type="button"
                      disabled={!jdText}
                      onClick={() => setJdText("")}
                      style={styles.ghostBtn}
                    >
                      Clear
                    </button>
                  </div>
                </div>
                <textarea
                  id="jd-text"
                  rows={10}
                  value={jdText}
                  onChange={(e) => setJdText(e.target.value)}
                  placeholder="I-paste dito ang job description..."
                  style={styles.textarea}
                />
              </div>

              <details
                onToggle={(e) => setUseAdvanced((e.currentTarget as HTMLDetailsElement).open)}
                style={styles.details}
              >
                <summary style={styles.summary}>Advanced (optional overrides)</summary>
                <div style={styles.advBody}>
                  <div style={styles.fieldGroup}>
                    <label style={styles.label} htmlFor="summary-override">
                      Custom Summary Override
                    </label>
                    <textarea
                      id="summary-override"
                      rows={3}
                      value={summary}
                      onChange={(e) => setSummary(e.target.value)}
                      placeholder="Optional—iwanang blank para sa auto summary."
                      style={styles.textarea}
                    />
                  </div>
                  <div style={styles.inlineControls}>
                    <label style={styles.inlineLabel}>
                      Recent Years
                      <input
                        type="number"
                        min={1}
                        max={40}
                        value={recentYears}
                        onChange={(e) => setRecentYears(Number(e.target.value) || 8)}
                        style={styles.numInput}
                      />
                    </label>
                    <label style={styles.inlineLabel}>
                      Max Skills
                      <input
                        type="number"
                        min={1}
                        max={60}
                        value={maxSkills}
                        onChange={(e) => setMaxSkills(Number(e.target.value) || 16)}
                        style={styles.numInput}
                      />
                    </label>
                    <label style={styles.checkLabel}>
                      <input
                        type="checkbox"
                        checked={includeEmptyRoles}
                        onChange={(e) => setIncludeEmptyRoles(e.target.checked)}
                      />
                      Include empty roles
                    </label>
                    <label style={styles.checkLabel}>
                      <input
                        type="checkbox"
                        checked={saveJdToScratch}
                        onChange={(e) => setSaveJdToScratch(e.target.checked)}
                      />
                      Save JD to scratch
                    </label>
                  </div>
                </div>
              </details>

              <button
                type="submit"
                disabled={generating || loadingDefaults}
                style={styles.primaryBtn}
              >
                {generating ? "Generating PDFs..." : "Generate Resume & Cover Letter"}
              </button>
            </form>

            <section style={styles.card}>
              <h2 style={styles.cardTitle}>Generated Output</h2>
              {!result ? (
                <p style={styles.muted}>
                  Wala pang output sa session na ito. I-submit ang form sa kaliwa para makagawa ng PDFs.
                </p>
              ) : (
                <div style={styles.outputStack}>
                  <div style={styles.metaBox}>
                    <div>
                      <strong>Applicant:</strong> {result.applicant_name || "John Ronald Santos"}
                    </div>
                    <div>
                      <strong>JD Saved:</strong> {String(result.jd_saved ?? false)}
                    </div>
                  </div>

                  <a href={resumeDownloadUrl} download={resumeFile} style={styles.downloadLink}>
                    Download Resume ({resumeFile})
                  </a>
                  <a href={coverDownloadUrl} download={coverFile} style={styles.downloadLink}>
                    Download Cover Letter ({coverFile})
                  </a>

                  <button
                    type="button"
                    onClick={() => setShowRawJson((v) => !v)}
                    style={styles.ghostBtn}
                  >
                    {showRawJson ? "Hide JSON" : "Show JSON"}
                  </button>
                  {showRawJson && (
                    <pre style={styles.jsonBox}>{JSON.stringify(result, null, 2)}</pre>
                  )}
                </div>
              )}
            </section>
          </div>
        )}

        {activeTab === "tracker" && (
          <section style={styles.card}>
            <div style={styles.jdHeader}>
              <h2 style={styles.cardTitle}>Recent Local Runs</h2>
              {trackerItems.length > 0 && (
                <button
                  type="button"
                  onClick={() => {
                    setTrackerItems([]);
                    localStorage.removeItem(TRACKER_KEY);
                  }}
                  style={styles.ghostBtn}
                >
                  Clear Log
                </button>
              )}
            </div>
            {trackerItems.length === 0 ? (
              <p style={styles.muted}>Walang naka-log na applications sa browser na ito.</p>
            ) : (
              <div style={styles.trackerList}>
                {trackerItems.map((item) => (
                  <div key={item.id} style={styles.trackerRow}>
                    <div>
                      <div style={{ fontWeight: 600, color: "#0f172a" }}>
                        {item.job_title} — {item.company}
                      </div>
                      <div style={styles.sidebarMeta}>{item.created_at}</div>
                    </div>
                    <div style={styles.btnRow}>
                      {item.resume_filename && (
                        <a
                          href={`${API_BASE}/api/download/resume?filename=${encodeURIComponent(item.resume_filename)}`}
                          style={styles.smallLink}
                        >
                          Resume PDF
                        </a>
                      )}
                      {item.cover_letter_filename && (
                        <a
                          href={`${API_BASE}/api/download/cover-letter?filename=${encodeURIComponent(item.cover_letter_filename)}`}
                          style={styles.smallLink}
                        >
                          Cover Letter PDF
                        </a>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        )}

        {activeTab === "profile" && (
          <section style={styles.card}>
            <h2 style={styles.cardTitle}>Master Profile &amp; Paths</h2>
            <dl style={styles.dl}>
              <dt style={styles.dt}>Profile Status</dt>
              <dd style={styles.dd}>{defaults?.profile_exists ? "READY" : "MISSING"}</dd>
              <dt style={styles.dt}>Profile Path</dt>
              <dd style={styles.dd}>{defaults?.profile_path || "N/A"}</dd>
              <dt style={styles.dt}>Scratch JD Path</dt>
              <dd style={styles.dd}>{defaults?.jd_path || "N/A"}</dd>
            </dl>
          </section>
        )}
      </main>
    </div>
  );
}

const styles: Record<string, React.CSSProperties> = {
  shell: {
    display: "flex",
    minHeight: "100vh",
    backgroundColor: "#f8fafc",
    color: "#0f172a",
    fontFamily: "Inter, system-ui, -apple-system, sans-serif",
  },
  sidebar: {
    width: "240px",
    backgroundColor: "#ffffff",
    borderRight: "1px solid #e2e8f0",
    padding: "1.25rem 1rem",
    display: "flex",
    flexDirection: "column",
    gap: "1.25rem",
  },
  brandRow: { display: "flex", alignItems: "center", gap: "0.75rem" },
  brandBadge: {
    width: "36px",
    height: "36px",
    borderRadius: "10px",
    backgroundColor: "#1d4ed8",
    color: "#ffffff",
    display: "grid",
    placeItems: "center",
    fontWeight: 700,
  },
  brandName: { fontWeight: 700, fontSize: "1rem" },
  brandSub: { fontSize: "0.75rem", color: "#64748b" },
  navList: { display: "flex", flexDirection: "column", gap: "0.35rem" },
  navItem: {
    textAlign: "left",
    padding: "0.6rem 0.75rem",
    borderRadius: "8px",
    border: "none",
    background: "transparent",
    color: "#334155",
    fontWeight: 500,
    cursor: "pointer",
  },
  navActive: {
    backgroundColor: "#eff6ff",
    color: "#1d4ed8",
    fontWeight: 600,
  },
  sidebarFooter: {
    marginTop: "auto",
    paddingTop: "0.85rem",
    borderTop: "1px solid #e2e8f0",
    fontSize: "0.82rem",
  },
  statusLine: { display: "flex", alignItems: "center", gap: "0.45rem", marginBottom: "0.35rem" },
  dot: { width: "8px", height: "8px", borderRadius: "999px", display: "inline-block" },
  sidebarMeta: { color: "#64748b", fontSize: "0.78rem" },
  main: { flex: 1, padding: "1.75rem", maxWidth: "1180px", width: "100%", margin: "0 auto" },
  topBar: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "flex-start",
    gap: "1rem",
    marginBottom: "1rem",
  },
  pageTitle: { margin: 0, fontSize: "1.5rem", fontWeight: 700 },
  pageSubtitle: { margin: "0.25rem 0 0", color: "#475569", fontSize: "0.9rem" },
  progressPill: {
    backgroundColor: "#eff6ff",
    color: "#1e40af",
    border: "1px solid #bfdbfe",
    padding: "0.45rem 0.8rem",
    borderRadius: "999px",
    fontSize: "0.85rem",
    whiteSpace: "nowrap",
  },
  stepperCard: {
    display: "flex",
    flexWrap: "wrap",
    gap: "1.5rem",
    backgroundColor: "#ffffff",
    border: "1px solid #e2e8f0",
    borderRadius: "12px",
    padding: "0.9rem 1.2rem",
    marginBottom: "1.1rem",
  },
  stepItem: { display: "flex", alignItems: "center", gap: "0.55rem", fontSize: "0.9rem" },
  stepCircle: {
    width: "22px",
    height: "22px",
    borderRadius: "999px",
    display: "grid",
    placeItems: "center",
    fontSize: "0.78rem",
    fontWeight: 700,
  },
  errorBanner: {
    backgroundColor: "#fef2f2",
    color: "#991b1b",
    border: "1px solid #fecaca",
    borderRadius: "10px",
    padding: "0.75rem 1rem",
    marginBottom: "1rem",
    fontSize: "0.9rem",
  },
  grid: {
    display: "grid",
    gridTemplateColumns: "minmax(0, 1.5fr) minmax(0, 1fr)",
    gap: "1.1rem",
    alignItems: "start",
  },
  card: {
    backgroundColor: "#ffffff",
    border: "1px solid #e2e8f0",
    borderRadius: "12px",
    padding: "1.2rem",
    boxShadow: "0 1px 2px rgba(15, 23, 42, 0.04)",
  },
  cardTitle: { margin: "0 0 0.85rem", fontSize: "1.05rem", fontWeight: 700 },
  fieldGroup: { marginBottom: "0.95rem" },
  label: { display: "block", fontSize: "0.86rem", fontWeight: 600, color: "#1e293b", marginBottom: "0.35rem" },
  jdHeader: { display: "flex", justifyContent: "space-between", alignItems: "center", gap: "0.5rem", marginBottom: "0.35rem" },
  btnRow: { display: "flex", gap: "0.4rem", flexWrap: "wrap" },
  input: {
    width: "100%",
    boxSizing: "border-box",
    padding: "0.6rem 0.75rem",
    borderRadius: "8px",
    border: "1px solid #cbd5e1",
    fontSize: "0.95rem",
  },
  textarea: {
    width: "100%",
    boxSizing: "border-box",
    padding: "0.65rem 0.75rem",
    borderRadius: "8px",
    border: "1px solid #cbd5e1",
    fontSize: "0.9rem",
    fontFamily: "inherit",
    resize: "vertical",
  },
  ghostBtn: {
    padding: "0.35rem 0.65rem",
    borderRadius: "7px",
    border: "1px solid #cbd5e1",
    backgroundColor: "#ffffff",
    color: "#334155",
    fontSize: "0.8rem",
    cursor: "pointer",
  },
  details: {
    border: "1px solid #e2e8f0",
    borderRadius: "9px",
    padding: "0.65rem 0.8rem",
    marginBottom: "1rem",
    backgroundColor: "#f8fafc",
  },
  summary: { cursor: "pointer", fontWeight: 600, fontSize: "0.88rem", color: "#334155" },
  advBody: { marginTop: "0.75rem" },
  inlineControls: { display: "flex", flexWrap: "wrap", gap: "0.85rem", alignItems: "center" },
  inlineLabel: { display: "flex", alignItems: "center", gap: "0.35rem", fontSize: "0.84rem" },
  checkLabel: { display: "flex", alignItems: "center", gap: "0.35rem", fontSize: "0.84rem" },
  numInput: { width: "4.2rem", padding: "0.3rem 0.45rem", borderRadius: "6px", border: "1px solid #cbd5e1" },
  primaryBtn: {
    width: "100%",
    padding: "0.75rem 1rem",
    borderRadius: "9px",
    border: "none",
    backgroundColor: "#1d4ed8",
    color: "#ffffff",
    fontWeight: 600,
    fontSize: "0.95rem",
    cursor: "pointer",
  },
  muted: { color: "#64748b", fontSize: "0.9rem", margin: 0 },
  outputStack: { display: "flex", flexDirection: "column", gap: "0.65rem" },
  metaBox: {
    backgroundColor: "#f8fafc",
    border: "1px solid #e2e8f0",
    borderRadius: "8px",
    padding: "0.65rem 0.75rem",
    fontSize: "0.86rem",
    display: "flex",
    flexDirection: "column",
    gap: "0.25rem",
  },
  downloadLink: {
    display: "block",
    padding: "0.65rem 0.85rem",
    borderRadius: "8px",
    backgroundColor: "#eff6ff",
    color: "#1d4ed8",
    border: "1px solid #bfdbfe",
    textDecoration: "none",
    fontWeight: 600,
    fontSize: "0.9rem",
  },
  smallLink: { color: "#1d4ed8", fontSize: "0.84rem", fontWeight: 600, textDecoration: "none" },
  jsonBox: {
    backgroundColor: "#0f172a",
    color: "#e2e8f0",
    padding: "0.75rem",
    borderRadius: "8px",
    fontSize: "0.78rem",
    overflowX: "auto",
    margin: 0,
  },
  trackerList: { display: "flex", flexDirection: "column", gap: "0.6rem" },
  trackerRow: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    gap: "1rem",
    padding: "0.75rem 0.9rem",
    border: "1px solid #e2e8f0",
    borderRadius: "9px",
  },
  dl: { margin: 0, display: "grid", gridTemplateColumns: "160px 1fr", gap: "0.5rem 1rem", fontSize: "0.88rem" },
  dt: { fontWeight: 600, color: "#475569" },
  dd: { margin: 0, wordBreak: "break-all" },
};

export default App;
