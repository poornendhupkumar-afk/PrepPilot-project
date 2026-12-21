import { useEffect, useState, type FormEvent } from "react";
import {
  CheckCircle2,
  FileUp,
  Loader2,
  Play,
  Send,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import { useToast } from "../context/ToastContext";
import { apiFetch, ApiError } from "../lib/api";

interface ProjectRecord {
  id: string;
  title: string;
  objective: string;
  techStack: string[];
  architectureNotes: string;
  individualContribution: string;
  githubUrl: string;
  inspectedSources: string[];
  analysis: {
    summary?: string;
    architectureAreas?: string[];
    potentialRisks?: string[];
    githubAccessNote?: string;
  };
  createdAt: string | null;
}

interface DefenceTurn {
  index: number;
  focusArea: string;
  question: string;
  answer: string | null;
  score: number | null;
  criteria?: Record<string, number>;
  strengths?: string[];
  gaps?: string[];
  summary?: string;
}

interface DefenceSession {
  id: string;
  projectId: string;
  projectTitle: string;
  status: "in_progress" | "completed";
  difficulty: string;
  totalQuestions: number;
  answeredCount: number;
  averageScore: number | null;
  turns: DefenceTurn[];
  report?: {
    averageScore: number;
    readinessBand: string;
    projectTitle: string;
    inspectedSources: string[];
    weakStages: string[];
    strengths: string[];
    improvements: string[];
    recommendations: string[];
  } | null;
}

export function ProjectDefencePage() {
  const { notify } = useToast();

  const [projects, setProjects] = useState<ProjectRecord[]>([]);
  const [sessions, setSessions] = useState<DefenceSession[]>([]);
  const [selectedProject, setSelectedProject] = useState<ProjectRecord | null>(null);
  const [activeSession, setActiveSession] = useState<DefenceSession | null>(null);
  const [loading, setLoading] = useState(true);

  const [showAddForm, setShowAddForm] = useState(false);
  const [title, setTitle] = useState("");
  const [objective, setObjective] = useState("");
  const [techStack, setTechStack] = useState("");
  const [architectureNotes, setArchitectureNotes] = useState("");
  const [individualContribution, setIndividualContribution] = useState("");
  const [githubUrl, setGithubUrl] = useState("");
  const [docFile, setDocFile] = useState<File | null>(null);
  const [creating, setCreating] = useState(false);

  const [difficulty, setDifficulty] = useState("Medium");
  const [questionCount, setQuestionCount] = useState(4);
  const [starting, setStarting] = useState(false);
  const [answerText, setAnswerText] = useState("");
  const [submittingAnswer, setSubmittingAnswer] = useState(false);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const res = await apiFetch<{
          projects: ProjectRecord[];
          sessions: DefenceSession[];
        }>("/api/v1/projects");
        if (!active) return;
        setProjects(res.projects);
        setSessions(res.sessions);
        if (res.projects[0]) {
          setSelectedProject(res.projects[0]);
        } else {
          setShowAddForm(true);
        }
      } catch {
        if (active) notify("Could not load projects.", "error");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [notify]);

  async function handleCreateProject(e: FormEvent) {
    e.preventDefault();
    setCreating(true);
    try {
      let res: { project: ProjectRecord };
      if (docFile) {
        const form = new FormData();
        form.append("title", title);
        form.append("objective", objective);
        form.append("techStack", techStack);
        form.append("architectureNotes", architectureNotes);
        form.append("individualContribution", individualContribution);
        form.append("githubUrl", githubUrl);
        form.append("file", docFile);
        res = await apiFetch<{ project: ProjectRecord }>("/api/v1/projects", {
          method: "POST",
          body: form,
        });
      } else {
        res = await apiFetch<{ project: ProjectRecord }>("/api/v1/projects", {
          method: "POST",
          body: JSON.stringify({
            title,
            objective,
            techStack,
            architectureNotes,
            individualContribution,
            githubUrl,
          }),
        });
      }
      setProjects((prev) => [res.project, ...prev]);
      setSelectedProject(res.project);
      setActiveSession(null);
      setShowAddForm(false);
      setTitle("");
      setObjective("");
      setTechStack("");
      setArchitectureNotes("");
      setIndividualContribution("");
      setGithubUrl("");
      setDocFile(null);
      notify("Project analyzed and ready for defence.", "success");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not add project.", "error");
    } finally {
      setCreating(false);
    }
  }

  async function handleDeleteProject(id: string) {
    try {
      await apiFetch(`/api/v1/projects/${id}`, { method: "DELETE" });
      const remaining = projects.filter((p) => p.id !== id);
      setProjects(remaining);
      setSessions((prev) => prev.filter((s) => s.projectId !== id));
      if (selectedProject?.id === id) {
        setSelectedProject(remaining[0] || null);
        setActiveSession(null);
        if (remaining.length === 0) setShowAddForm(true);
      }
      notify("Project removed.", "info");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not delete project.", "error");
    }
  }

  async function handleStartDefence() {
    if (!selectedProject) return;
    setStarting(true);
    try {
      const res = await apiFetch<{ session: DefenceSession }>(
        `/api/v1/projects/${selectedProject.id}/defence/start`,
        {
          method: "POST",
          body: JSON.stringify({ difficulty, questionCount }),
        }
      );
      setActiveSession(res.session);
      setSessions((prev) => [res.session, ...prev]);
      setAnswerText("");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not start defence session.", "error");
    } finally {
      setStarting(false);
    }
  }

  async function handleSubmitDefenceAnswer(e: FormEvent) {
    e.preventDefault();
    if (!activeSession || !answerText.trim()) return;
    setSubmittingAnswer(true);
    try {
      const res = await apiFetch<{ session: DefenceSession }>(
        `/api/v1/projects/defence/${activeSession.id}/answer`,
        {
          method: "POST",
          body: JSON.stringify({ answer: answerText.trim() }),
        }
      );
      setActiveSession(res.session);
      setSessions((prev) => prev.map((s) => (s.id === res.session.id ? res.session : s)));
      setAnswerText("");
      if (res.session.status === "completed") {
        notify("Project Defence Readiness Report generated.", "success");
      }
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not evaluate answer.", "error");
    } finally {
      setSubmittingAnswer(false);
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

  const currentOpenTurn =
    activeSession && activeSession.status === "in_progress"
      ? activeSession.turns[activeSession.turns.length - 1]
      : null;

  return (
    <div className="max-w-5xl mx-auto space-y-8 pp-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 pb-6 border-b border-[var(--border-subtle)]">
        <div className="space-y-1.5">
          <h1 className="font-editorial text-3xl sm:text-4xl">AI Project Defence Simulator</h1>
          <p className="text-sm text-[var(--text-secondary)] max-w-2xl">
            Defend your actual academic or personal projects against escalating panel questions on
            architecture, trade-offs, failure modes, and individual contribution.
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            setShowAddForm((prev) => !prev);
            setActiveSession(null);
          }}
          className="pp-btn-secondary text-xs self-start sm:self-auto"
        >
          {showAddForm ? "Back to Projects" : "+ Add Project"}
        </button>
      </div>

      {showAddForm ? (
        <form onSubmit={handleCreateProject} className="max-w-2xl mx-auto pp-surface rounded-xl p-6 sm:p-8 space-y-5">
          <div>
            <h2 className="text-lg font-semibold">Register a project for defence</h2>
            <p className="text-xs text-[var(--text-muted)] mt-0.5">
              Provide accurate architecture notes and your personal contribution. Public GitHub
              links are inspected only if accessible.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="sm:col-span-2">
              <label htmlFor="proj-title" className="block text-sm font-medium mb-1">
                Project Title
              </label>
              <input
                id="proj-title"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., PrepPilot AI — Interview Preparation Platform"
                className="pp-input"
              />
            </div>

            <div className="sm:col-span-2">
              <label htmlFor="proj-stack" className="block text-sm font-medium mb-1">
                Technologies Used (comma-separated)
              </label>
              <input
                id="proj-stack"
                required
                value={techStack}
                onChange={(e) => setTechStack(e.target.value)}
                placeholder="Python, Flask, PostgreSQL, React, OpenAI API, Docker"
                className="pp-input"
              />
            </div>

            <div className="sm:col-span-2">
              <label htmlFor="proj-obj" className="block text-sm font-medium mb-1">
                Project Objective
              </label>
              <textarea
                id="proj-obj"
                rows={2}
                required
                value={objective}
                onChange={(e) => setObjective(e.target.value)}
                placeholder="What problem does this project solve and for whom?"
                className="pp-input text-sm"
              />
            </div>

            <div className="sm:col-span-2">
              <label htmlFor="proj-arch" className="block text-sm font-medium mb-1">
                Architecture, APIs &amp; Database Design
              </label>
              <textarea
                id="proj-arch"
                rows={3}
                value={architectureNotes}
                onChange={(e) => setArchitectureNotes(e.target.value)}
                placeholder="Describe backend services, data models, auth, caching, or external APIs..."
                className="pp-input text-sm"
              />
            </div>

            <div className="sm:col-span-2">
              <label htmlFor="proj-contrib" className="block text-sm font-medium mb-1">
                Your Individual Contribution
              </label>
              <textarea
                id="proj-contrib"
                rows={2}
                value={individualContribution}
                onChange={(e) => setIndividualContribution(e.target.value)}
                placeholder="What modules, bugs, or architectural decisions did YOU personally own?"
                className="pp-input text-sm"
              />
            </div>

            <div>
              <label htmlFor="proj-gh" className="block text-sm font-medium mb-1">
                Public GitHub URL (optional)
              </label>
              <input
                id="proj-gh"
                value={githubUrl}
                onChange={(e) => setGithubUrl(e.target.value)}
                placeholder="https://github.com/user/repo"
                className="pp-input text-sm"
              />
            </div>

            <div>
              <label className="block text-sm font-medium mb-1">
                README / Doc Upload (optional)
              </label>
              <label className="pp-input flex items-center gap-2 text-xs text-[var(--text-secondary)] cursor-pointer">
                <FileUp className="w-4 h-4 shrink-0" />
                <span className="truncate">{docFile ? docFile.name : "Upload .md, .txt, or .pdf"}</span>
                <input
                  type="file"
                  accept=".md,.txt,.pdf"
                  onChange={(e) => setDocFile(e.target.files?.[0] || null)}
                  className="hidden"
                />
              </label>
            </div>
          </div>

          <div className="pt-2 flex justify-end gap-2">
            {projects.length > 0 && (
              <button
                type="button"
                onClick={() => setShowAddForm(false)}
                className="pp-btn-ghost"
              >
                Cancel
              </button>
            )}
            <button type="submit" disabled={creating} className="pp-btn-primary">
              {creating ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Analyzing Project...
                </>
              ) : (
                "Save & Analyze Project"
              )}
            </button>
          </div>
        </form>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
          <div className="lg:col-span-4 space-y-5">
            <div className="space-y-2">
              <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)] px-1">
                Your Projects ({projects.length})
              </div>
              <div className="divide-y divide-[var(--border-subtle)] border-t border-b border-[var(--border-subtle)]">
                {projects.map((p) => (
                  <div
                    key={p.id}
                    className={`py-3 px-2.5 flex items-center justify-between gap-2 ${
                      selectedProject?.id === p.id
                        ? "bg-[var(--accent-primary-soft)]"
                        : "hover:bg-[var(--bg-subtle)]/50"
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => {
                        setSelectedProject(p);
                        setActiveSession(null);
                      }}
                      className="text-left flex-1 min-w-0 cursor-pointer"
                    >
                      <div className="text-sm font-medium truncate">{p.title}</div>
                      <div className="text-xs text-[var(--text-muted)] truncate">
                        {p.techStack.slice(0, 3).join(", ")}
                      </div>
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDeleteProject(p.id)}
                      aria-label="Delete project"
                      className="p-1.5 text-[var(--text-muted)] hover:text-[var(--status-danger)] cursor-pointer"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>
            </div>

            {sessions.length > 0 && (
              <div className="space-y-2">
                <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)] px-1">
                  Defence History ({sessions.length})
                </div>
                <div className="divide-y divide-[var(--border-subtle)] border-t border-b border-[var(--border-subtle)]">
                  {sessions.slice(0, 6).map((s) => (
                    <button
                      key={s.id}
                      type="button"
                      onClick={() => setActiveSession(s)}
                      className={`w-full text-left py-2.5 px-2.5 text-xs flex items-center justify-between gap-2 cursor-pointer ${
                        activeSession?.id === s.id
                          ? "bg-[var(--accent-primary-soft)]"
                          : "hover:bg-[var(--bg-subtle)]/50"
                      }`}
                    >
                      <span className="truncate font-medium">{s.projectTitle}</span>
                      <span className="font-mono-num text-[var(--accent-primary)] shrink-0">
                        {s.averageScore !== null ? `${s.averageScore}/10` : "Active"}
                      </span>
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>

          <div className="lg:col-span-8 space-y-6">
            {activeSession ? (
              <div className="space-y-6">
                <div className="pp-surface rounded-xl p-5 flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="text-xs text-[var(--text-muted)]">
                      Project Defence Panel • {activeSession.difficulty}
                    </div>
                    <h2 className="text-lg font-semibold">{activeSession.projectTitle}</h2>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="pp-badge font-mono-num">
                      {activeSession.answeredCount}/{activeSession.totalQuestions} answered
                    </span>
                    <button
                      type="button"
                      onClick={() => setActiveSession(null)}
                      className="pp-btn-ghost text-xs py-1 px-2"
                    >
                      Overview
                    </button>
                  </div>
                </div>

                {activeSession.report && (
                  <div className="pp-surface rounded-xl p-6 space-y-4 pp-fade-in">
                    <div className="flex flex-wrap items-baseline justify-between gap-3 border-b border-[var(--border-subtle)] pb-4">
                      <div>
                        <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--status-success)]">
                          <CheckCircle2 className="w-4 h-4" />
                          Project Defence Readiness Report
                        </div>
                        <h3 className="text-lg font-semibold mt-1">
                          {activeSession.report.readinessBand}
                        </h3>
                      </div>
                      <span className="font-mono-num text-2xl font-semibold text-[var(--accent-primary)]">
                        {activeSession.report.averageScore} / 10
                      </span>
                    </div>

                    {activeSession.report.strengths.length > 0 && (
                      <div className="space-y-1">
                        <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                          Key Defence Strengths
                        </div>
                        <ul className="text-xs text-[var(--text-secondary)] space-y-1 pl-4 m-0 list-disc">
                          {activeSession.report.strengths.map((s, i) => (
                            <li key={i}>{s}</li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {activeSession.report.improvements.length > 0 && (
                      <div className="space-y-1 pt-2 border-t border-[var(--border-subtle)]">
                        <div className="text-xs font-semibold uppercase tracking-wider text-[var(--accent-amber)]">
                          Areas to Tighten Before Your Interview
                        </div>
                        <ul className="text-xs text-[var(--text-secondary)] space-y-1 pl-4 m-0 list-disc">
                          {activeSession.report.improvements.map((g, i) => (
                            <li key={i}>{g}</li>
                          ))}
                        </ul>
                      </div>
                    )}

                    <div className="space-y-1 pt-2 border-t border-[var(--border-subtle)]">
                      <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                        Recommended Next Steps
                      </div>
                      <ul className="text-xs text-[var(--text-secondary)] space-y-1 pl-4 m-0 list-disc">
                        {activeSession.report.recommendations.map((r, i) => (
                          <li key={i}>{r}</li>
                        ))}
                      </ul>
                    </div>
                  </div>
                )}

                {currentOpenTurn && (
                  <form onSubmit={handleSubmitDefenceAnswer} className="pp-surface rounded-xl p-6 space-y-4">
                    <div className="flex items-center justify-between gap-2">
                      <span className="pp-badge pp-badge-accent text-xs">
                        Q{currentOpenTurn.index} • {currentOpenTurn.focusArea}
                      </span>
                    </div>
                    <p className="text-base font-medium leading-relaxed m-0">
                      {currentOpenTurn.question}
                    </p>
                    <textarea
                      rows={5}
                      required
                      disabled={submittingAnswer}
                      value={answerText}
                      onChange={(e) => setAnswerText(e.target.value)}
                      placeholder="Explain your exact architecture, why you chose this approach over alternatives, failure handling, and your individual contribution..."
                      className="pp-input text-sm leading-relaxed"
                    />
                    <div className="flex justify-end">
                      <button
                        type="submit"
                        disabled={submittingAnswer || answerText.trim().length < 5}
                        className="pp-btn-primary"
                      >
                        {submittingAnswer ? (
                          <>
                            <Loader2 className="w-4 h-4 animate-spin" />
                            Evaluating Defence...
                          </>
                        ) : (
                          <>
                            <Send className="w-4 h-4" />
                            Submit Defence Answer
                          </>
                        )}
                      </button>
                    </div>
                  </form>
                )}

                {activeSession.turns.filter((t) => t.answer).length > 0 && (
                  <div className="space-y-4">
                    <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                      Evaluated Defence Turns
                    </div>
                    {activeSession.turns
                      .filter((t) => t.answer)
                      .map((turn) => (
                        <div key={turn.index} className="pp-surface rounded-xl p-5 space-y-3">
                          <div className="flex items-start justify-between gap-3">
                            <div>
                              <span className="text-xs text-[var(--text-muted)]">
                                Q{turn.index} • {turn.focusArea}
                              </span>
                              <div className="text-sm font-medium mt-0.5">{turn.question}</div>
                            </div>
                            {turn.score !== null && (
                              <span className="pp-badge pp-badge-accent font-mono-num shrink-0">
                                {turn.score}/10
                              </span>
                            )}
                          </div>
                          <div className="pl-3 border-l-2 border-[var(--border-strong)] text-xs text-[var(--text-secondary)]">
                            {turn.answer}
                          </div>
                          {turn.summary && (
                            <p className="text-xs text-[var(--text-secondary)] m-0 leading-relaxed">
                              {turn.summary}
                            </p>
                          )}
                        </div>
                      ))}
                  </div>
                )}
              </div>
            ) : selectedProject ? (
              <div className="pp-surface rounded-xl p-6 sm:p-8 space-y-6">
                <div className="space-y-2 border-b border-[var(--border-subtle)] pb-5">
                  <div className="flex flex-wrap gap-1.5">
                    {selectedProject.techStack.map((t) => (
                      <span key={t} className="pp-badge text-xs">
                        {t}
                      </span>
                    ))}
                  </div>
                  <h2 className="text-2xl font-semibold">{selectedProject.title}</h2>
                  <p className="text-sm text-[var(--text-secondary)] leading-relaxed">
                    {selectedProject.analysis.summary || selectedProject.objective}
                  </p>
                </div>

                <div className="space-y-2">
                  <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--accent-primary)]">
                    <ShieldCheck className="w-4 h-4" />
                    Verified Inspected Sources
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedProject.inspectedSources.map((src) => (
                      <span key={src} className="pp-badge text-[11px]">
                        {src}
                      </span>
                    ))}
                  </div>
                  {selectedProject.analysis.githubAccessNote && (
                    <p className="text-xs text-[var(--text-muted)] m-0">
                      {selectedProject.analysis.githubAccessNote}
                    </p>
                  )}
                </div>

                {selectedProject.analysis.architectureAreas && (
                  <div className="space-y-1.5">
                    <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                      Panel Evaluation Focus Areas
                    </div>
                    <ul className="text-xs text-[var(--text-secondary)] space-y-1 pl-4 m-0 list-disc">
                      {selectedProject.analysis.architectureAreas.map((a) => (
                        <li key={a}>{a}</li>
                      ))}
                    </ul>
                  </div>
                )}

                <div className="pt-4 border-t border-[var(--border-subtle)] flex flex-wrap items-end justify-between gap-4">
                  <div className="flex flex-wrap gap-3">
                    <div>
                      <label htmlFor="def-diff" className="block text-xs font-medium mb-1">
                        Panel Rigor
                      </label>
                      <select
                        id="def-diff"
                        value={difficulty}
                        onChange={(e) => setDifficulty(e.target.value)}
                        className="pp-input py-1.5 text-xs w-auto"
                      >
                        <option value="Easy">Standard Fresher</option>
                        <option value="Medium">Campus Technical Panel</option>
                        <option value="Hard">Deep Architecture Grill</option>
                      </select>
                    </div>
                    <div>
                      <label htmlFor="def-cnt" className="block text-xs font-medium mb-1">
                        Questions
                      </label>
                      <select
                        id="def-cnt"
                        value={questionCount}
                        onChange={(e) => setQuestionCount(Number(e.target.value))}
                        className="pp-input py-1.5 text-xs w-auto"
                      >
                        <option value={3}>3 questions</option>
                        <option value={4}>4 questions</option>
                        <option value={5}>5 questions</option>
                      </select>
                    </div>
                  </div>

                  <button
                    type="button"
                    disabled={starting}
                    onClick={handleStartDefence}
                    className="pp-btn-primary"
                  >
                    {starting ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <Play className="w-4 h-4" />
                    )}
                    Start Defence Panel
                  </button>
                </div>
              </div>
            ) : null}
          </div>
        </div>
      )}
    </div>
  );
}
