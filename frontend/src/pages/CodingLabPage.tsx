import { useCallback, useEffect, useMemo, useState } from "react";
import CodeMirror from "@uiw/react-codemirror";
import { cpp } from "@codemirror/lang-cpp";
import { java } from "@codemirror/lang-java";
import { javascript } from "@codemirror/lang-javascript";
import { python } from "@codemirror/lang-python";
import { oneDark } from "@codemirror/theme-one-dark";
import {
  AlertCircle,
  CheckCircle2,
  Loader2,
  Mic,
  Play,
  RotateCcw,
  Save,
  Send,
  Sparkles,
  XCircle,
} from "lucide-react";
import { useTheme } from "../context/ThemeContext";
import { useToast } from "../context/ToastContext";
import { apiFetch, ApiError } from "../lib/api";

interface ProblemSummary {
  slug: string;
  title: string;
  difficulty: string;
  topic: string;
  sampleCount: number;
  hiddenCount: number;
  userStatus: "solved" | "attempted" | "unstarted";
}

interface LanguageInfo {
  id: string;
  label: string;
  ext: string;
}

interface ProblemDetail {
  slug: string;
  title: string;
  difficulty: string;
  topic: string;
  description: string;
  inputFormat: string;
  outputFormat: string;
  constraints: string[];
  examples: Array<{ input: string; output: string; explanation: string }>;
  sampleTests: Array<{ input: string; expected: string }>;
  hiddenCount: number;
  hints: string[];
  complexity: { time: string; space: string };
  starterCode: Record<string, string>;
}

interface SampleTestResult {
  index: number;
  input: string;
  expected: string;
  actual: string;
  stderr: string;
  passed: boolean;
  timedOut: boolean;
  runtimeMs: number | null;
}

interface ExecutionResult {
  status: string;
  provider?: string;
  message?: string;
  compileError?: string | null;
  samplePassed?: number;
  sampleTotal?: number;
  hiddenPassed?: number;
  hiddenTotal?: number;
  sampleResults?: SampleTestResult[];
  hiddenSummary?: { passed: number; total: number; allPassed: boolean } | null;
  runtimeMs?: number | null;
}

interface SubmissionSummary {
  id: string;
  language: string;
  status: string;
  samplePassed: number;
  sampleTotal: number;
  hiddenPassed: number;
  hiddenTotal: number;
  runtimeMs: number | null;
  createdAt: string | null;
}

interface CoachResponse {
  action: string;
  aiGenerated: boolean;
  headline: string;
  points: string[];
  timeComplexity: string;
  spaceComplexity: string;
  followUpQuestion: string;
  explanationScore: number | null;
}

type LeftTab = "problem" | "coach" | "explain" | "submissions";

export function CodingLabPage() {
  const { theme } = useTheme();
  const { notify } = useToast();

  const [problems, setProblems] = useState<ProblemSummary[]>([]);
  const [languages, setLanguages] = useState<LanguageInfo[]>([]);
  const [engineInfo, setEngineInfo] = useState<{
    provider: string;
    timeoutSeconds: number;
    memoryLimitMb: number;
  } | null>(null);
  const [loadingList, setLoadingList] = useState(true);

  const [selectedSlug, setSelectedSlug] = useState("");
  const [topicFilter, setTopicFilter] = useState("All");
  const [problem, setProblem] = useState<ProblemDetail | null>(null);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [submissions, setSubmissions] = useState<SubmissionSummary[]>([]);
  const [loadingProblem, setLoadingProblem] = useState(false);

  const [language, setLanguage] = useState("python");
  const [code, setCode] = useState("");
  const [leftTab, setLeftTab] = useState<LeftTab>("problem");
  const [revealedHints, setRevealedHints] = useState(0);

  const [running, setRunning] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [savingDraft, setSavingDraft] = useState(false);
  const [execution, setExecution] = useState<ExecutionResult | null>(null);

  const [coachLoading, setCoachLoading] = useState(false);
  const [coachResult, setCoachResult] = useState<CoachResponse | null>(null);
  const [approachText, setApproachText] = useState("");
  const [dictating, setDictating] = useState(false);

  const loadProblemDetail = useCallback(
    async (slug: string, langToUse: string) => {
      setLoadingProblem(true);
      setExecution(null);
      setCoachResult(null);
      setRevealedHints(0);
      try {
        const res = await apiFetch<{
          problem: ProblemDetail;
          drafts: Record<string, string>;
          submissions: SubmissionSummary[];
        }>(`/api/v1/coding/problems/${slug}`);
        setProblem(res.problem);
        setDrafts(res.drafts || {});
        setSubmissions(res.submissions || []);
        setCode(res.drafts?.[langToUse] ?? res.problem.starterCode[langToUse] ?? "");
      } catch (err) {
        notify(err instanceof ApiError ? err.message : "Could not load problem.", "error");
      } finally {
        setLoadingProblem(false);
      }
    },
    [notify]
  );

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const res = await apiFetch<{
          problems: ProblemSummary[];
          languages: LanguageInfo[];
          engine: { provider: string; timeoutSeconds: number; memoryLimitMb: number };
        }>("/api/v1/coding/problems");
        if (!active) return;
        setProblems(res.problems);
        setLanguages(res.languages);
        setEngineInfo(res.engine);
        if (res.problems[0]) {
          setSelectedSlug(res.problems[0].slug);
          await loadProblemDetail(res.problems[0].slug, "python");
        }
      } catch {
        if (active) notify("Could not load Coding Lab.", "error");
      } finally {
        if (active) setLoadingList(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [loadProblemDetail, notify]);

  const editorExtensions = useMemo(() => {
    switch (language) {
      case "cpp":
      case "c":
        return [cpp()];
      case "java":
        return [java()];
      case "javascript":
        return [javascript()];
      default:
        return [python()];
    }
  }, [language]);

  const topics = useMemo(() => {
    const uniq = Array.from(new Set(problems.map((p) => p.topic)));
    return ["All", ...uniq];
  }, [problems]);

  const filteredProblems = useMemo(
    () => problems.filter((p) => topicFilter === "All" || p.topic === topicFilter),
    [problems, topicFilter]
  );

  function handleLanguageSwitch(nextLang: string) {
    if (problem) {
      setDrafts((prev) => ({ ...prev, [language]: code }));
      const nextCode = drafts[nextLang] ?? problem.starterCode[nextLang] ?? "";
      setCode(nextCode);
    }
    setLanguage(nextLang);
    setExecution(null);
  }

  function handleSelectProblem(nextSlug: string) {
    setSelectedSlug(nextSlug);
    loadProblemDetail(nextSlug, language);
  }

  function handleResetCode() {
    if (!problem) return;
    setCode(problem.starterCode[language] || "");
    notify("Reset to starter template.", "info");
  }

  async function handleSaveDraft() {
    if (!problem) return;
    setSavingDraft(true);
    try {
      await apiFetch(`/api/v1/coding/problems/${problem.slug}/draft`, {
        method: "PUT",
        body: JSON.stringify({ language, code }),
      });
      setDrafts((prev) => ({ ...prev, [language]: code }));
      notify("Code progress saved.", "success");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Failed to save draft.", "error");
    } finally {
      setSavingDraft(false);
    }
  }

  async function handleRunSamples() {
    if (!problem) return;
    setRunning(true);
    setExecution(null);
    try {
      const res = await apiFetch<{ execution: ExecutionResult }>(
        `/api/v1/coding/problems/${problem.slug}/run`,
        {
          method: "POST",
          body: JSON.stringify({ language, code }),
        }
      );
      setExecution(res.execution);
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Code execution request failed.", "error");
    } finally {
      setRunning(false);
    }
  }

  async function handleSubmitSolution() {
    if (!problem) return;
    setSubmitting(true);
    setExecution(null);
    try {
      const res = await apiFetch<{
        execution: ExecutionResult;
        submission: SubmissionSummary;
      }>(`/api/v1/coding/problems/${problem.slug}/submit`, {
        method: "POST",
        body: JSON.stringify({ language, code }),
      });
      setExecution(res.execution);
      if (res.submission) {
        setSubmissions((prev) => [res.submission, ...prev]);
        if (res.submission.status === "passed") {
          setProblems((prev) =>
            prev.map((p) => (p.slug === problem.slug ? { ...p, userStatus: "solved" } : p))
          );
          notify("All sample and hidden tests passed!", "success");
        }
      }
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Submission failed.", "error");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleCoachAction(
    action: "hint" | "debug" | "edge_cases" | "complexity" | "explain_approach"
  ) {
    if (!problem) return;
    setCoachLoading(true);
    try {
      const lastErr =
        execution?.compileError ||
        execution?.sampleResults?.find((r) => !r.passed)?.stderr ||
        "";
      const res = await apiFetch<{ coach: CoachResponse }>(
        `/api/v1/coding/problems/${problem.slug}/coach`,
        {
          method: "POST",
          body: JSON.stringify({
            language,
            code,
            action,
            lastError: lastErr,
            explanation: approachText,
          }),
        }
      );
      setCoachResult(res.coach);
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "AI Coach request failed.", "error");
    } finally {
      setCoachLoading(false);
    }
  }

  function handleVoiceDictation() {
    const SpeechRec =
      (window as unknown as Record<string, unknown>).SpeechRecognition ||
      (window as unknown as Record<string, unknown>).webkitSpeechRecognition;
    if (!SpeechRec) {
      notify("Browser speech dictation is unavailable here. Type your explanation directly.", "info");
      return;
    }
    const recognition = new (SpeechRec as new () => {
      lang: string;
      interimResults: boolean;
      onresult: (ev: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
      onend: () => void;
      onerror: () => void;
      start: () => void;
    })();
    recognition.lang = "en-US";
    recognition.interimResults = false;
    setDictating(true);
    recognition.onresult = (ev) => {
      const spoken = ev.results[0]?.[0]?.transcript || "";
      if (spoken) {
        setApproachText((prev) => (prev ? `${prev} ${spoken}` : spoken));
      }
    };
    recognition.onend = () => setDictating(false);
    recognition.onerror = () => setDictating(false);
    recognition.start();
  }

  if (loadingList) {
    return (
      <div className="space-y-4">
        <div className="pp-skeleton h-12 w-full rounded-xl" />
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <div className="lg:col-span-5 pp-skeleton h-[520px] rounded-xl" />
          <div className="lg:col-span-7 pp-skeleton h-[520px] rounded-xl" />
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-5 pp-fade-in">
      <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-[var(--border-subtle)]">
        <div className="flex flex-wrap items-center gap-2.5">
          <select
            aria-label="Filter by topic"
            value={topicFilter}
            onChange={(e) => {
              const nextTopic = e.target.value;
              setTopicFilter(nextTopic);
              const firstMatch = problems.find(
                (p) => nextTopic === "All" || p.topic === nextTopic
              );
              if (firstMatch && firstMatch.slug !== selectedSlug) {
                handleSelectProblem(firstMatch.slug);
              }
            }}
            className="pp-input w-auto py-1.5 text-xs sm:text-sm"
          >
            {topics.map((t) => (
              <option key={t} value={t}>
                {t === "All" ? "All Topics (14)" : t}
              </option>
            ))}
          </select>

          <select
            aria-label="Select coding problem"
            value={selectedSlug}
            onChange={(e) => handleSelectProblem(e.target.value)}
            className="pp-input w-auto max-w-xs py-1.5 text-xs sm:text-sm font-medium"
          >
            {filteredProblems.map((p) => (
              <option key={p.slug} value={p.slug}>
                {p.userStatus === "solved" ? "✓ " : ""}
                {p.title} ({p.difficulty})
              </option>
            ))}
          </select>
        </div>

        <div className="flex items-center gap-2 text-xs text-[var(--text-muted)]">
          {engineInfo && (
            <span className="font-mono-num">
              Sandbox: {engineInfo.provider} • {engineInfo.timeoutSeconds}s / {engineInfo.memoryLimitMb}MB
            </span>
          )}
        </div>
      </div>

      {loadingProblem || !problem ? (
        <div className="py-20 flex justify-center">
          <Loader2 className="w-6 h-6 animate-spin text-[var(--accent-primary)]" />
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
          <section className="lg:col-span-5 pp-surface rounded-xl overflow-hidden flex flex-col">
            <div className="flex items-center gap-4 px-4 border-b border-[var(--border-subtle)] overflow-x-auto pp-no-scrollbar">
              {(
                [
                  ["problem", "Problem"],
                  ["coach", "AI Coach"],
                  ["explain", "Explain Approach"],
                  ["submissions", `History (${submissions.length})`],
                ] as const
              ).map(([tabKey, label]) => (
                <button
                  key={tabKey}
                  type="button"
                  onClick={() => setLeftTab(tabKey)}
                  className={`py-3 text-xs sm:text-sm font-medium whitespace-nowrap border-b-2 transition-colors cursor-pointer ${
                    leftTab === tabKey
                      ? "border-[var(--accent-primary)] text-[var(--text-primary)]"
                      : "border-transparent text-[var(--text-muted)] hover:text-[var(--text-primary)]"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            <div className="p-5 space-y-5 max-h-[68vh] overflow-y-auto">
              {leftTab === "problem" && (
                <>
                  <div className="space-y-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span
                        className={`pp-badge text-[11px] ${
                          problem.difficulty === "Easy"
                            ? "pp-badge-accent"
                            : "pp-badge-amber"
                        }`}
                      >
                        {problem.difficulty}
                      </span>
                      <span className="pp-badge text-[11px]">{problem.topic}</span>
                      <span className="text-[11px] font-mono-num text-[var(--text-muted)]">
                        {problem.sampleTests.length} sample • {problem.hiddenCount} hidden
                      </span>
                    </div>
                    <h2 className="text-lg font-semibold">{problem.title}</h2>
                    <p className="text-sm text-[var(--text-secondary)] leading-relaxed">
                      {problem.description}
                    </p>
                  </div>

                  <div className="space-y-2 text-xs">
                    <div>
                      <div className="font-semibold text-[var(--text-primary)] mb-0.5">
                        Input Format
                      </div>
                      <p className="text-[var(--text-secondary)] whitespace-pre-line m-0">
                        {problem.inputFormat}
                      </p>
                    </div>
                    <div>
                      <div className="font-semibold text-[var(--text-primary)] mb-0.5">
                        Output Format
                      </div>
                      <p className="text-[var(--text-secondary)] m-0">{problem.outputFormat}</p>
                    </div>
                  </div>

                  <div className="space-y-3">
                    <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                      Examples
                    </div>
                    {problem.examples.map((ex, idx) => (
                      <div
                        key={idx}
                        className="p-3 rounded-lg bg-[var(--bg-subtle)] border border-[var(--border-subtle)] space-y-1.5 font-mono-num text-xs"
                      >
                        <div>
                          <span className="text-[var(--text-muted)]">Input:</span>
                          <pre className="mt-0.5 mb-0 whitespace-pre-wrap">{ex.input}</pre>
                        </div>
                        <div>
                          <span className="text-[var(--text-muted)]">Output:</span>{" "}
                          <span>{ex.output}</span>
                        </div>
                        <div className="font-sans text-[11px] text-[var(--text-secondary)] pt-1">
                          {ex.explanation}
                        </div>
                      </div>
                    ))}
                  </div>

                  <div className="space-y-1.5">
                    <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                      Constraints
                    </div>
                    <ul className="text-xs font-mono-num text-[var(--text-secondary)] space-y-1 pl-4 m-0 list-disc">
                      {problem.constraints.map((c) => (
                        <li key={c}>{c}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="pt-3 border-t border-[var(--border-subtle)] space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-semibold text-[var(--text-muted)]">
                        Progressive Hints ({revealedHints}/{problem.hints.length})
                      </span>
                      {revealedHints < problem.hints.length && (
                        <button
                          type="button"
                          onClick={() => setRevealedHints((h) => h + 1)}
                          className="pp-btn-ghost text-xs py-1 px-2 text-[var(--accent-primary)]"
                        >
                          Reveal hint
                        </button>
                      )}
                    </div>
                    {problem.hints.slice(0, revealedHints).map((hint, idx) => (
                      <p
                        key={idx}
                        className="text-xs text-[var(--text-secondary)] p-2.5 rounded-md bg-[var(--bg-subtle)] m-0 leading-relaxed"
                      >
                        {idx + 1}. {hint}
                      </p>
                    ))}
                  </div>
                </>
              )}

              {leftTab === "coach" && (
                <div className="space-y-4">
                  <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
                    Get structured engineering hints, edge cases, bug checks, and complexity
                    analysis on your current code without spoiling the complete solution.
                  </p>

                  <div className="grid grid-cols-2 gap-2">
                    <button
                      type="button"
                      disabled={coachLoading}
                      onClick={() => handleCoachAction("hint")}
                      className="pp-btn-secondary text-xs py-2"
                    >
                      <Sparkles className="w-3.5 h-3.5" />
                      Progressive Hint
                    </button>
                    <button
                      type="button"
                      disabled={coachLoading}
                      onClick={() => handleCoachAction("debug")}
                      className="pp-btn-secondary text-xs py-2"
                    >
                      Debug Logic
                    </button>
                    <button
                      type="button"
                      disabled={coachLoading}
                      onClick={() => handleCoachAction("edge_cases")}
                      className="pp-btn-secondary text-xs py-2"
                    >
                      Suggest Edge Cases
                    </button>
                    <button
                      type="button"
                      disabled={coachLoading}
                      onClick={() => handleCoachAction("complexity")}
                      className="pp-btn-secondary text-xs py-2"
                    >
                      Analyze Complexity
                    </button>
                  </div>

                  {coachLoading && (
                    <div className="py-6 flex items-center justify-center gap-2 text-xs text-[var(--text-muted)]">
                      <Loader2 className="w-4 h-4 animate-spin text-[var(--accent-primary)]" />
                      Reviewing your code...
                    </div>
                  )}

                  {coachResult && !coachLoading && (
                    <div className="p-4 rounded-lg bg-[var(--bg-subtle)] border border-[var(--border-subtle)] space-y-3 pp-fade-in">
                      <div className="text-sm font-semibold">{coachResult.headline}</div>
                      {(coachResult.timeComplexity || coachResult.spaceComplexity) && (
                        <div className="flex flex-wrap gap-2 text-[11px] font-mono-num">
                          {coachResult.timeComplexity && (
                            <span className="pp-badge">Time: {coachResult.timeComplexity}</span>
                          )}
                          {coachResult.spaceComplexity && (
                            <span className="pp-badge">Space: {coachResult.spaceComplexity}</span>
                          )}
                        </div>
                      )}
                      <ul className="text-xs text-[var(--text-secondary)] space-y-1.5 pl-4 m-0 list-disc leading-relaxed">
                        {coachResult.points.map((pt, i) => (
                          <li key={i}>{pt}</li>
                        ))}
                      </ul>
                      {coachResult.followUpQuestion && (
                        <p className="text-xs text-[var(--text-muted)] pt-2 border-t border-[var(--border-subtle)] m-0">
                          <strong>Interviewer Follow-up:</strong> {coachResult.followUpQuestion}
                        </p>
                      )}
                    </div>
                  )}
                </div>
              )}

              {leftTab === "explain" && (
                <div className="space-y-4">
                  <div className="space-y-1">
                    <h3 className="text-sm font-semibold">Interview Simulation: Explain Your Approach</h3>
                    <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
                      In real campus interviews, explaining your algorithm and Big-O complexity is
                      just as important as passing tests. Walk through your approach below.
                    </p>
                  </div>

                  <textarea
                    rows={5}
                    value={approachText}
                    onChange={(e) => setApproachText(e.target.value)}
                    placeholder="Explain your brute-force baseline, the optimization or data structure you chose, key edge cases, and time/space complexity..."
                    className="pp-input text-xs leading-relaxed"
                  />

                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <button
                      type="button"
                      onClick={handleVoiceDictation}
                      className="pp-btn-secondary text-xs py-1.5 px-3"
                    >
                      <Mic className={`w-3.5 h-3.5 ${dictating ? "text-[var(--status-danger)] animate-pulse" : ""}`} />
                      {dictating ? "Listening..." : "Dictate Explanation"}
                    </button>
                    <button
                      type="button"
                      disabled={coachLoading || !approachText.trim()}
                      onClick={() => handleCoachAction("explain_approach")}
                      className="pp-btn-primary text-xs py-1.5 px-3.5"
                    >
                      {coachLoading ? "Evaluating..." : "Evaluate Explanation"}
                    </button>
                  </div>

                  {coachResult && coachResult.action === "explain_approach" && !coachLoading && (
                    <div className="p-4 rounded-lg bg-[var(--bg-subtle)] border border-[var(--border-subtle)] space-y-2.5 pp-fade-in">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-semibold">{coachResult.headline}</span>
                        {coachResult.explanationScore !== null && (
                          <span className="pp-badge pp-badge-accent font-mono-num">
                            {coachResult.explanationScore}/10
                          </span>
                        )}
                      </div>
                      <ul className="text-xs text-[var(--text-secondary)] space-y-1 pl-4 m-0 list-disc">
                        {coachResult.points.map((pt, i) => (
                          <li key={i}>{pt}</li>
                        ))}
                      </ul>
                      {coachResult.followUpQuestion && (
                        <p className="text-xs text-[var(--text-muted)] pt-2 border-t border-[var(--border-subtle)] m-0">
                          <strong>Follow-up:</strong> {coachResult.followUpQuestion}
                        </p>
                      )}
                    </div>
                  )}
                </div>
              )}

              {leftTab === "submissions" && (
                <div className="space-y-3">
                  {submissions.length === 0 ? (
                    <p className="text-xs text-[var(--text-muted)]">
                      No submissions recorded for this problem yet. Click Submit to verify against
                      sample and hidden tests.
                    </p>
                  ) : (
                    <div className="divide-y divide-[var(--border-subtle)] border-t border-b border-[var(--border-subtle)]">
                      {submissions.map((sub) => (
                        <div key={sub.id} className="py-3 flex items-center justify-between gap-3 text-xs">
                          <div>
                            <div className="font-medium capitalize">
                              {sub.status.replace("_", " ")} •{" "}
                              <span className="font-mono-num uppercase">{sub.language}</span>
                            </div>
                            <div className="text-[var(--text-muted)] mt-0.5 font-mono-num">
                              Sample {sub.samplePassed}/{sub.sampleTotal} • Hidden{" "}
                              {sub.hiddenPassed}/{sub.hiddenTotal}
                            </div>
                          </div>
                          {sub.runtimeMs !== null && (
                            <span className="font-mono-num text-[var(--text-muted)]">
                              {sub.runtimeMs}ms
                            </span>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          </section>

          <section className="lg:col-span-7 space-y-4">
            <div className="pp-surface rounded-xl overflow-hidden">
              <div className="px-4 py-2.5 border-b border-[var(--border-subtle)] bg-[var(--bg-subtle)]/60 flex flex-wrap items-center justify-between gap-2">
                <select
                  aria-label="Programming language"
                  value={language}
                  onChange={(e) => handleLanguageSwitch(e.target.value)}
                  className="pp-input w-auto py-1 text-xs font-medium"
                >
                  {languages.map((lang) => (
                    <option key={lang.id} value={lang.id}>
                      {lang.label}
                    </option>
                  ))}
                </select>

                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={handleResetCode}
                    className="pp-btn-ghost text-xs py-1.5 px-2.5"
                    title="Reset starter code"
                  >
                    <RotateCcw className="w-3.5 h-3.5" />
                    Reset
                  </button>
                  <button
                    type="button"
                    disabled={savingDraft}
                    onClick={handleSaveDraft}
                    className="pp-btn-ghost text-xs py-1.5 px-2.5"
                  >
                    <Save className="w-3.5 h-3.5" />
                    {savingDraft ? "Saving..." : "Save"}
                  </button>
                  <button
                    type="button"
                    disabled={running || submitting}
                    onClick={handleRunSamples}
                    className="pp-btn-secondary text-xs py-1.5 px-3"
                  >
                    {running ? (
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                    ) : (
                      <Play className="w-3.5 h-3.5" />
                    )}
                    Run Sample
                  </button>
                  <button
                    type="button"
                    disabled={running || submitting}
                    onClick={handleSubmitSolution}
                    className="pp-btn-primary text-xs py-1.5 px-3.5"
                  >
                    {submitting ? (
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                    ) : (
                      <Send className="w-3.5 h-3.5" />
                    )}
                    Submit
                  </button>
                </div>
              </div>

              <div className="text-sm">
                <CodeMirror
                  value={code}
                  height="380px"
                  theme={theme === "dark" ? oneDark : "light"}
                  extensions={editorExtensions}
                  onChange={(val) => setCode(val)}
                  basicSetup={{
                    lineNumbers: true,
                    highlightActiveLineGutter: true,
                    autocompletion: true,
                    bracketMatching: true,
                  }}
                />
              </div>
            </div>

            <div className="pp-surface rounded-xl p-5 space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                  Execution Output
                </h3>
                {execution?.runtimeMs !== undefined && execution?.runtimeMs !== null && (
                  <span className="font-mono-num text-xs text-[var(--text-muted)]">
                    Total runtime: {execution.runtimeMs}ms
                  </span>
                )}
              </div>

              {!execution ? (
                <p className="text-xs text-[var(--text-muted)] m-0">
                  Click <strong>Run Sample</strong> to verify visible examples, or{" "}
                  <strong>Submit</strong> to evaluate against both sample and hidden placement test
                  cases inside the isolated execution engine.
                </p>
              ) : execution.status === "engine_unavailable" ? (
                <div className="p-3.5 rounded-lg bg-[var(--accent-amber-soft)] border border-[var(--accent-amber-border)] text-xs text-[var(--text-primary)] flex items-start gap-2.5">
                  <AlertCircle className="w-4 h-4 shrink-0 mt-0.5 text-[var(--accent-amber)]" />
                  <div className="space-y-1">
                    <div className="font-semibold">Isolated Execution Engine Unavailable</div>
                    <p className="text-[var(--text-secondary)] m-0 leading-relaxed">
                      {execution.message}
                    </p>
                  </div>
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="flex flex-wrap items-center gap-3">
                    {execution.status === "passed" ? (
                      <span className="inline-flex items-center gap-1.5 text-sm font-semibold text-[var(--status-success)]">
                        <CheckCircle2 className="w-4 h-4" />
                        Passed
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1.5 text-sm font-semibold text-[var(--status-danger)]">
                        <XCircle className="w-4 h-4" />
                        {execution.compileError ? "Compilation Error" : "Tests Failed"}
                      </span>
                    )}
                    <span className="pp-badge font-mono-num">
                      Sample Tests: {execution.samplePassed}/{execution.sampleTotal}
                    </span>
                    {execution.hiddenSummary && (
                      <span
                        className={`pp-badge font-mono-num ${
                          execution.hiddenSummary.allPassed ? "pp-badge-accent" : "pp-badge-amber"
                        }`}
                      >
                        Hidden Tests: {execution.hiddenSummary.passed}/{execution.hiddenSummary.total}
                      </span>
                    )}
                  </div>

                  {execution.compileError && (
                    <pre className="p-3 rounded-lg bg-[var(--status-danger-soft)] text-[var(--status-danger)] text-xs font-mono-num overflow-x-auto m-0">
                      {execution.compileError}
                    </pre>
                  )}

                  {execution.sampleResults && execution.sampleResults.length > 0 && (
                    <div className="space-y-2.5">
                      {execution.sampleResults.map((res) => (
                        <div
                          key={res.index}
                          className="p-3 rounded-lg bg-[var(--bg-subtle)] border border-[var(--border-subtle)] text-xs font-mono-num space-y-1"
                        >
                          <div className="flex items-center justify-between font-sans">
                            <span className="font-semibold">Sample Case #{res.index}</span>
                            <span
                              className={
                                res.passed
                                  ? "text-[var(--status-success)] font-medium"
                                  : "text-[var(--status-danger)] font-medium"
                              }
                            >
                              {res.passed ? "Passed" : res.timedOut ? "Timed Out" : "Failed"}
                            </span>
                          </div>
                          <div>
                            <span className="text-[var(--text-muted)]">Expected:</span> {res.expected}
                          </div>
                          <div>
                            <span className="text-[var(--text-muted)]">Actual:</span>{" "}
                            {res.actual || "(empty)"}
                          </div>
                          {res.stderr && (
                            <div className="text-[var(--status-danger)] whitespace-pre-wrap">
                              stderr: {res.stderr}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
