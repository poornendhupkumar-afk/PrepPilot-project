import { useEffect, useState, type ChangeEvent, type FormEvent } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  FileUp,
  Loader2,
  Search,
  Trash2,
} from "lucide-react";
import { useToast } from "../context/ToastContext";
import { apiFetch, ApiError } from "../lib/api";

interface ResumeExtracted {
  education?: string[];
  skills?: string[];
  projects?: string[];
  internshipsAndExperience?: string[];
  certifications?: string[];
  achievements?: string[];
  aiEnhanced?: boolean;
}

interface ResumeMatch {
  matchScorePct: number;
  matchedSkills: string[];
  missingSkills: string[];
  importantKeywords: string[];
  improvementSuggestions: string[];
  likelyTechnicalQuestions: string[];
  likelyHrQuestions: string[];
  preparationRecommendations: string[];
}

interface ResumeRecord {
  id: string;
  filename: string;
  extracted: ResumeExtracted;
  lastJdText: string;
  lastMatch: ResumeMatch | null;
  charCount: number;
  createdAt: string | null;
}

export function ResumeAnalyzerPage() {
  const { notify } = useToast();

  const [resumes, setResumes] = useState<ResumeRecord[]>([]);
  const [selected, setSelected] = useState<ResumeRecord | null>(null);
  const [loading, setLoading] = useState(true);

  const [inputMode, setInputMode] = useState<"upload" | "paste">("upload");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [pastedText, setPastedText] = useState("");
  const [jdText, setJdText] = useState("");
  const [analyzing, setAnalyzing] = useState(false);
  const [matching, setMatching] = useState(false);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const res = await apiFetch<{ resumes: ResumeRecord[] }>("/api/v1/resumes");
        if (!active) return;
        setResumes(res.resumes);
        if (res.resumes[0]) {
          setSelected(res.resumes[0]);
          setJdText(res.resumes[0].lastJdText || "");
        }
      } catch {
        if (active) notify("Could not load saved resumes.", "error");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [notify]);

  function handleFilePick(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0] || null;
    setSelectedFile(file);
  }

  async function handleAnalyze(e: FormEvent) {
    e.preventDefault();
    setAnalyzing(true);
    try {
      let res: { resume: ResumeRecord };
      if (inputMode === "upload" && selectedFile) {
        const form = new FormData();
        form.append("file", selectedFile);
        if (jdText.trim()) form.append("jobDescription", jdText.trim());
        res = await apiFetch<{ resume: ResumeRecord }>("/api/v1/resumes/analyze", {
          method: "POST",
          body: form,
        });
      } else {
        res = await apiFetch<{ resume: ResumeRecord }>("/api/v1/resumes/analyze", {
          method: "POST",
          body: JSON.stringify({
            resumeText: pastedText,
            filename: "pasted-resume.txt",
            jobDescription: jdText,
          }),
        });
      }
      setResumes((prev) => [res.resume, ...prev]);
      setSelected(res.resume);
      setSelectedFile(null);
      setPastedText("");
      notify("Resume parsed and stored privately.", "success");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not analyze resume.", "error");
    } finally {
      setAnalyzing(false);
    }
  }

  async function handleRunMatch(e: FormEvent) {
    e.preventDefault();
    if (!selected) return;
    setMatching(true);
    try {
      const res = await apiFetch<{ resume: ResumeRecord }>(
        `/api/v1/resumes/${selected.id}/match`,
        {
          method: "POST",
          body: JSON.stringify({ jobDescription: jdText }),
        }
      );
      setSelected(res.resume);
      setResumes((prev) => prev.map((r) => (r.id === res.resume.id ? res.resume : r)));
      notify("Job description comparison updated.", "success");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "JD comparison failed.", "error");
    } finally {
      setMatching(false);
    }
  }

  async function handleDelete(id: string) {
    try {
      await apiFetch(`/api/v1/resumes/${id}`, { method: "DELETE" });
      const remaining = resumes.filter((r) => r.id !== id);
      setResumes(remaining);
      if (selected?.id === id) {
        setSelected(remaining[0] || null);
        setJdText(remaining[0]?.lastJdText || "");
      }
      notify("Resume deleted.", "info");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not delete resume.", "error");
    }
  }

  if (loading) {
    return (
      <div className="max-w-5xl mx-auto space-y-6">
        <div className="pp-skeleton h-12 w-64" />
        <div className="pp-skeleton h-80 w-full rounded-xl" />
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto space-y-8 pp-fade-in">
      <div className="space-y-1.5 pb-6 border-b border-[var(--border-subtle)]">
        <h1 className="font-editorial text-3xl sm:text-4xl">Resume Analyzer &amp; JD Matcher</h1>
        <p className="text-sm text-[var(--text-secondary)] max-w-2xl">
          Extract real skills, projects, and education from your resume and compare directly against
          a job description—without fabricating qualifications.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        <div className="lg:col-span-5 space-y-6">
          <form onSubmit={handleAnalyze} className="pp-surface rounded-xl p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold">Add Resume</h2>
              <div className="flex items-center gap-2 text-xs">
                <button
                  type="button"
                  onClick={() => setInputMode("upload")}
                  className={`px-2 py-1 rounded cursor-pointer ${
                    inputMode === "upload"
                      ? "bg-[var(--accent-primary-soft)] text-[var(--accent-primary-ink)] font-medium"
                      : "text-[var(--text-muted)]"
                  }`}
                >
                  Upload PDF
                </button>
                <button
                  type="button"
                  onClick={() => setInputMode("paste")}
                  className={`px-2 py-1 rounded cursor-pointer ${
                    inputMode === "paste"
                      ? "bg-[var(--accent-primary-soft)] text-[var(--accent-primary-ink)] font-medium"
                      : "text-[var(--text-muted)]"
                  }`}
                >
                  Paste Text
                </button>
              </div>
            </div>

            {inputMode === "upload" ? (
              <label className="block p-5 rounded-lg border border-dashed border-[var(--border-strong)] bg-[var(--bg-canvas)] text-center cursor-pointer hover:border-[var(--accent-primary)] transition-colors">
                <FileUp className="w-5 h-5 mx-auto text-[var(--text-muted)] mb-2" />
                <div className="text-xs font-medium">
                  {selectedFile ? selectedFile.name : "Choose a PDF, TXT, or Markdown resume (max 5 MB)"}
                </div>
                <input
                  type="file"
                  accept=".pdf,.txt,.md"
                  onChange={handleFilePick}
                  className="hidden"
                />
              </label>
            ) : (
              <textarea
                rows={6}
                value={pastedText}
                onChange={(e) => setPastedText(e.target.value)}
                placeholder="Paste your resume content (Education, Technical Skills, Projects, Internships, Certifications)..."
                className="pp-input text-xs leading-relaxed"
              />
            )}

            <button
              type="submit"
              disabled={analyzing || (inputMode === "upload" ? !selectedFile : pastedText.trim().length < 40)}
              className="pp-btn-primary w-full"
            >
              {analyzing ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Analyzing Resume...
                </>
              ) : (
                "Analyze Resume"
              )}
            </button>
          </form>

          {resumes.length > 0 && (
            <div className="space-y-2">
              <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)] px-1">
                Your Resumes ({resumes.length})
              </div>
              <div className="divide-y divide-[var(--border-subtle)] border-t border-b border-[var(--border-subtle)]">
                {resumes.map((rec) => {
                  const isActive = selected?.id === rec.id;
                  return (
                    <div
                      key={rec.id}
                      className={`py-3 px-2.5 flex items-center justify-between gap-2 ${
                        isActive ? "bg-[var(--accent-primary-soft)]" : "hover:bg-[var(--bg-subtle)]/50"
                      }`}
                    >
                      <button
                        type="button"
                        onClick={() => {
                          setSelected(rec);
                          setJdText(rec.lastJdText || "");
                        }}
                        className="text-left flex-1 min-w-0 cursor-pointer"
                      >
                        <div className="text-sm font-medium truncate">{rec.filename}</div>
                        <div className="text-xs text-[var(--text-muted)]">
                          {(rec.extracted.skills || []).length} skills detected
                          {rec.lastMatch ? ` • ${rec.lastMatch.matchScorePct}% JD match` : ""}
                        </div>
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDelete(rec.id)}
                        aria-label="Delete resume"
                        className="p-1.5 text-[var(--text-muted)] hover:text-[var(--status-danger)] cursor-pointer"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>

        <div className="lg:col-span-7 space-y-6">
          {!selected ? (
            <div className="pp-surface rounded-xl p-10 text-center space-y-2">
              <h2 className="text-base font-semibold">Upload or paste a resume to begin</h2>
              <p className="text-sm text-[var(--text-secondary)] max-w-md mx-auto">
                PrepPilot extracts your actual skills, projects, and education, then matches them
                against any job description to surface skill gaps and likely interview questions.
              </p>
            </div>
          ) : (
            <>
              <div className="pp-surface rounded-xl p-6 space-y-5">
                <div className="flex items-center justify-between gap-3 border-b border-[var(--border-subtle)] pb-4">
                  <div>
                    <h2 className="text-base font-semibold">{selected.filename}</h2>
                    <p className="text-xs text-[var(--text-muted)]">
                      Extracted strictly from supplied resume text ({selected.charCount} chars)
                    </p>
                  </div>
                  <Link to="/app/interviews?category=technical" className="pp-btn-secondary text-xs py-1.5 px-3">
                    Practise Resume Round
                    <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                </div>

                <div className="space-y-4 text-sm">
                  <div>
                    <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)] mb-2">
                      Detected Skills ({(selected.extracted.skills || []).length})
                    </div>
                    {(selected.extracted.skills || []).length === 0 ? (
                      <p className="text-xs text-[var(--text-muted)]">No recognized technical skills listed explicitly.</p>
                    ) : (
                      <div className="flex flex-wrap gap-1.5">
                        {(selected.extracted.skills || []).map((skill) => (
                          <span key={skill} className="pp-badge text-xs">
                            {skill}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>

                  {(
                    [
                      ["Projects", selected.extracted.projects],
                      ["Internships & Experience", selected.extracted.internshipsAndExperience],
                      ["Education", selected.extracted.education],
                      ["Certifications", selected.extracted.certifications],
                      ["Achievements", selected.extracted.achievements],
                    ] as Array<[string, string[] | undefined]>
                  ).map(
                    ([label, list]) =>
                      list &&
                      list.length > 0 && (
                        <div key={label} className="space-y-1.5 pt-2 border-t border-[var(--border-subtle)]">
                          <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                            {label}
                          </div>
                          <ul className="text-xs text-[var(--text-secondary)] space-y-1 pl-4 m-0 list-disc leading-relaxed">
                            {list.map((item, idx) => (
                              <li key={idx}>{item}</li>
                            ))}
                          </ul>
                        </div>
                      )
                  )}
                </div>
              </div>

              <form onSubmit={handleRunMatch} className="pp-surface rounded-xl p-6 space-y-4">
                <div>
                  <h3 className="text-base font-semibold">Match Against a Job Description</h3>
                  <p className="text-xs text-[var(--text-muted)] mt-0.5">
                    Paste a campus placement JD or internship role description to compare skill
                    coverage and generate tailored questions.
                  </p>
                </div>
                <textarea
                  rows={5}
                  value={jdText}
                  onChange={(e) => setJdText(e.target.value)}
                  placeholder="Paste target job description requirements, tech stack, and responsibilities..."
                  className="pp-input text-xs leading-relaxed"
                />
                <div className="flex justify-end">
                  <button
                    type="submit"
                    disabled={matching || jdText.trim().length < 20}
                    className="pp-btn-primary"
                  >
                    {matching ? (
                      <>
                        <Loader2 className="w-4 h-4 animate-spin" />
                        Comparing...
                      </>
                    ) : (
                      <>
                        <Search className="w-4 h-4" />
                        Compare with Job Description
                      </>
                    )}
                  </button>
                </div>
              </form>

              {selected.lastMatch && (
                <div className="pp-surface rounded-xl p-6 space-y-5 pp-fade-in">
                  <div className="flex items-baseline justify-between border-b border-[var(--border-subtle)] pb-4">
                    <div>
                      <div className="text-xs font-semibold uppercase tracking-wider text-[var(--accent-primary)]">
                        Job Description Match Analysis
                      </div>
                      <p className="text-xs text-[var(--text-muted)] mt-0.5">
                        Keyword &amp; skill overlap between your resume and the pasted JD
                      </p>
                    </div>
                    <span className="font-mono-num text-2xl font-semibold text-[var(--accent-primary)]">
                      {selected.lastMatch.matchScorePct}%
                    </span>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <div className="text-xs font-semibold text-[var(--status-success)]">
                        Matched Skills ({selected.lastMatch.matchedSkills.length})
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {selected.lastMatch.matchedSkills.length === 0 ? (
                          <span className="text-xs text-[var(--text-muted)]">None matched directly</span>
                        ) : (
                          selected.lastMatch.matchedSkills.map((s) => (
                            <span key={s} className="pp-badge pp-badge-accent text-xs">
                              {s}
                            </span>
                          ))
                        )}
                      </div>
                    </div>

                    <div className="space-y-2">
                      <div className="text-xs font-semibold text-[var(--accent-amber)]">
                        Missing / Underrepresented ({selected.lastMatch.missingSkills.length})
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {selected.lastMatch.missingSkills.length === 0 ? (
                          <span className="text-xs text-[var(--text-muted)]">All detected JD skills covered</span>
                        ) : (
                          selected.lastMatch.missingSkills.map((s) => (
                            <span key={s} className="pp-badge pp-badge-amber text-xs">
                              {s}
                            </span>
                          ))
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="space-y-2 pt-3 border-t border-[var(--border-subtle)]">
                    <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                      Honest Resume Improvements
                    </div>
                    <ul className="text-xs text-[var(--text-secondary)] space-y-1.5 pl-4 m-0 list-disc leading-relaxed">
                      {selected.lastMatch.improvementSuggestions.map((s, i) => (
                        <li key={i}>{s}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="space-y-2 pt-3 border-t border-[var(--border-subtle)]">
                    <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                      Likely Technical Questions Based on Your Resume
                    </div>
                    <ul className="text-xs text-[var(--text-secondary)] space-y-1.5 pl-4 m-0 list-disc leading-relaxed">
                      {selected.lastMatch.likelyTechnicalQuestions.map((q, i) => (
                        <li key={i}>{q}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="space-y-2 pt-3 border-t border-[var(--border-subtle)]">
                    <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                      Likely HR Questions &amp; Prep Focus
                    </div>
                    <ul className="text-xs text-[var(--text-secondary)] space-y-1.5 pl-4 m-0 list-disc leading-relaxed">
                      {selected.lastMatch.likelyHrQuestions.map((q, i) => (
                        <li key={i}>{q}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
