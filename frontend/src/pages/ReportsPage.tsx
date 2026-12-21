import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ArrowRight, Download, Loader2, Trash2 } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { apiFetch, ApiError } from "../lib/api";
import { exportInterviewReportPdf, exportReadinessSummaryPdf } from "../lib/pdfExport";
import type { InterviewSessionDetail, InterviewSessionSummary } from "../types";

interface SkillDimension {
  key: string;
  label: string;
  scorePct: number | null;
  evidenceCount: number;
  sourceType: "objective" | "ai_qualitative" | "blended";
  note: string;
}

interface ReadinessAnalytics {
  overallReadinessPct: number | null;
  measuredDimensions: number;
  totalDimensions: number;
  skills: SkillDimension[];
  comparison: {
    hasComparison: boolean;
    previousAvgPct: number | null;
    currentAvgPct: number | null;
    deltaPct: number | null;
    trend: "improving" | "steady" | "declining" | "baseline";
    timeline: Array<{ label: string; scorePct: number; date: string }>;
  };
  weakTopics: Array<{ topic: string; scorePct: number; recommendation: string }>;
  recommendations: string[];
  objectiveMetrics: {
    quizzesCompleted: number;
    averageQuizPct: number | null;
    verifiedCodingSubmissions: number;
    codingProblemsSolved: number;
    activeDaysLast14: number;
    roadmapTasksCompleted: number;
    roadmapTasksTotal: number;
  };
  qualitativeMetrics: {
    interviewsCompleted: number;
    averageInterviewScore: number | null;
    projectDefencesCompleted: number;
    averageDefenceScore: number | null;
    hrStoriesReviewed: number;
  };
  rubric: {
    methodology: string;
    disclaimer: string;
  };
}

export function ReportsPage() {
  const { user } = useAuth();
  const { notify } = useToast();
  const [searchParams, setSearchParams] = useSearchParams();

  const selectedId = searchParams.get("session");
  const [activeTab, setActiveTab] = useState<"analytics" | "sessions">(
    selectedId ? "sessions" : "analytics"
  );

  const [analytics, setAnalytics] = useState<ReadinessAnalytics | null>(null);
  const [sessions, setSessions] = useState<InterviewSessionSummary[]>([]);
  const [selected, setSelected] = useState<InterviewSessionDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);

  const loadDetail = useCallback(async (id: string) => {
    setLoadingDetail(true);
    try {
      const res = await apiFetch<{ status: string; session: InterviewSessionDetail }>(
        `/api/v1/interviews/${id}`
      );
      setSelected(res.session);
    } catch {
      setSelected(null);
    } finally {
      setLoadingDetail(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const [analyticsRes, sessionsRes] = await Promise.all([
          apiFetch<{ analytics: ReadinessAnalytics }>("/api/v1/analytics/readiness"),
          apiFetch<{ sessions: InterviewSessionSummary[] }>("/api/v1/interviews"),
        ]);
        if (!active) return;
        setAnalytics(analyticsRes.analytics);
        setSessions(sessionsRes.sessions);
        const targetId = selectedId || sessionsRes.sessions[0]?.id;
        if (targetId) {
          await loadDetail(targetId);
        }
      } catch {
        if (active) notify("Failed to load progress analytics.", "error");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [loadDetail, notify, selectedId]);

  async function handleSelect(id: string) {
    setSearchParams({ session: id });
    await loadDetail(id);
  }

  async function handleDelete(id: string) {
    try {
      await apiFetch(`/api/v1/interviews/${id}`, { method: "DELETE" });
      const remaining = sessions.filter((s) => s.id !== id);
      setSessions(remaining);
      notify("Interview session removed.", "info");
      if (selected?.id === id) {
        if (remaining[0]) {
          handleSelect(remaining[0].id);
        } else {
          setSelected(null);
          setSearchParams({});
        }
      }
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not delete session.", "error");
    }
  }

  if (loading) {
    return (
      <div className="max-w-5xl mx-auto space-y-6">
        <div className="pp-skeleton h-14 w-64" />
        <div className="pp-skeleton h-80 w-full rounded-xl" />
      </div>
    );
  }

  const sourceLabel = (t: SkillDimension["sourceType"]) =>
    t === "objective" ? "Objective" : t === "blended" ? "Blended" : "AI Qualitative";

  return (
    <div className="max-w-5xl mx-auto space-y-8 pp-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 pb-6 border-b border-[var(--border-subtle)]">
        <div className="space-y-1">
          <h1 className="font-editorial text-3xl sm:text-4xl">Progress &amp; Readiness</h1>
          <p className="text-sm text-[var(--text-secondary)]">
            Track skill growth across all 8 placement dimensions, review session reports, and export
            PDF summaries.
          </p>
        </div>

        {analytics && (
          <button
            type="button"
            onClick={() =>
              exportReadinessSummaryPdf({
                candidateName: user?.fullName || "Student",
                targetRole: user?.profile?.targetRole || "Engineering Placement",
                overallReadinessPct: analytics.overallReadinessPct,
                measuredDimensions: analytics.measuredDimensions,
                totalDimensions: analytics.totalDimensions,
                skills: analytics.skills,
                recommendations: analytics.recommendations,
                disclaimer: analytics.rubric.disclaimer,
              })
            }
            className="pp-btn-secondary text-xs py-2 px-3 self-start sm:self-auto"
          >
            <Download className="w-3.5 h-3.5" />
            Export Readiness PDF
          </button>
        )}
      </div>

      <div className="flex items-center gap-6 border-b border-[var(--border-subtle)]">
        <button
          type="button"
          onClick={() => setActiveTab("analytics")}
          className={`pb-3 text-sm font-medium border-b-2 transition-colors cursor-pointer ${
            activeTab === "analytics"
              ? "border-[var(--accent-primary)] text-[var(--text-primary)]"
              : "border-transparent text-[var(--text-muted)] hover:text-[var(--text-primary)]"
          }`}
        >
          Readiness Analytics
        </button>
        <button
          type="button"
          onClick={() => setActiveTab("sessions")}
          className={`pb-3 text-sm font-medium border-b-2 transition-colors cursor-pointer ${
            activeTab === "sessions"
              ? "border-[var(--accent-primary)] text-[var(--text-primary)]"
              : "border-transparent text-[var(--text-muted)] hover:text-[var(--text-primary)]"
          }`}
        >
          Interview Reports ({sessions.length})
        </button>
      </div>

      {activeTab === "analytics" && analytics && (
        <div className="space-y-8">
          <div className="pp-surface rounded-xl grid grid-cols-1 sm:grid-cols-3 divide-y sm:divide-y-0 sm:divide-x divide-[var(--border-subtle)]">
            <div className="p-5">
              <div className="text-xs text-[var(--text-muted)]">Overall Readiness</div>
              <div className="mt-1 font-mono-num text-2xl font-semibold text-[var(--accent-primary)]">
                {analytics.overallReadinessPct !== null ? `${analytics.overallReadinessPct}%` : "—"}
              </div>
              <div className="text-xs text-[var(--text-secondary)] mt-0.5">
                {analytics.measuredDimensions} of {analytics.totalDimensions} skill areas measured
              </div>
            </div>

            <div className="p-5">
              <div className="text-xs text-[var(--text-muted)]">Previous vs Current</div>
              <div className="mt-1 font-mono-num text-2xl font-semibold">
                {analytics.comparison.hasComparison && analytics.comparison.deltaPct !== null
                  ? `${analytics.comparison.deltaPct > 0 ? "+" : ""}${analytics.comparison.deltaPct}%`
                  : "Baseline"}
              </div>
              <div className="text-xs text-[var(--text-secondary)] mt-0.5">
                {analytics.comparison.hasComparison
                  ? `${analytics.comparison.previousAvgPct}% earlier → ${analytics.comparison.currentAvgPct}% recent`
                  : "Complete 2+ scored activities to compare"}
              </div>
            </div>

            <div className="p-5">
              <div className="text-xs text-[var(--text-muted)]">14-Day Activity</div>
              <div className="mt-1 font-mono-num text-2xl font-semibold">
                {analytics.objectiveMetrics.activeDaysLast14} day(s)
              </div>
              <div className="text-xs text-[var(--text-secondary)] mt-0.5">
                {analytics.objectiveMetrics.roadmapTasksCompleted}/
                {analytics.objectiveMetrics.roadmapTasksTotal} roadmap tasks done
              </div>
            </div>
          </div>

          <section className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                8-Dimension Skill Breakdown
              </h2>
              <span className="text-xs text-[var(--text-muted)]">
                Objective results shown separately from AI qualitative ratings
              </span>
            </div>

            <div className="pp-surface rounded-xl p-6 grid grid-cols-1 lg:grid-cols-2 gap-x-8 gap-y-5">
              {analytics.skills.map((skill) => (
                <div key={skill.key} className="space-y-1.5">
                  <div className="flex items-center justify-between gap-2 text-sm">
                    <div className="flex items-center gap-2 min-w-0">
                      <span className="font-medium truncate">{skill.label}</span>
                      <span className="pp-badge text-[10px]">{sourceLabel(skill.sourceType)}</span>
                    </div>
                    <span className="font-mono-num text-xs font-semibold text-[var(--accent-primary)] shrink-0">
                      {skill.scorePct !== null ? `${skill.scorePct}%` : "Not measured"}
                    </span>
                  </div>
                  <div className="h-2 rounded-full bg-[var(--bg-muted)] overflow-hidden">
                    <div
                      className="h-full bg-[var(--accent-primary)] rounded-full transition-all"
                      style={{ width: `${skill.scorePct ?? 0}%` }}
                    />
                  </div>
                  <p className="text-[11px] text-[var(--text-muted)] m-0">{skill.note}</p>
                </div>
              ))}
            </div>
          </section>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <section className="pp-surface rounded-xl p-6 space-y-3">
              <div className="text-xs font-semibold uppercase tracking-wider text-[var(--accent-primary)]">
                Objectively Measured Results
              </div>
              <div className="divide-y divide-[var(--border-subtle)] text-sm">
                <div className="py-2.5 flex justify-between">
                  <span className="text-[var(--text-secondary)]">Technical Quizzes Completed</span>
                  <span className="font-mono-num font-medium">
                    {analytics.objectiveMetrics.quizzesCompleted}
                  </span>
                </div>
                <div className="py-2.5 flex justify-between">
                  <span className="text-[var(--text-secondary)]">Average Quiz Accuracy</span>
                  <span className="font-mono-num font-medium">
                    {analytics.objectiveMetrics.averageQuizPct !== null
                      ? `${analytics.objectiveMetrics.averageQuizPct}%`
                      : "—"}
                  </span>
                </div>
                <div className="py-2.5 flex justify-between">
                  <span className="text-[var(--text-secondary)]">Verified Coding Problems Solved</span>
                  <span className="font-mono-num font-medium">
                    {analytics.objectiveMetrics.codingProblemsSolved}
                  </span>
                </div>
                <div className="py-2.5 flex justify-between">
                  <span className="text-[var(--text-secondary)]">Roadmap Tasks Completed</span>
                  <span className="font-mono-num font-medium">
                    {analytics.objectiveMetrics.roadmapTasksCompleted}/
                    {analytics.objectiveMetrics.roadmapTasksTotal}
                  </span>
                </div>
              </div>
            </section>

            <section className="pp-surface rounded-xl p-6 space-y-3">
              <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                AI-Generated Qualitative Evaluations
              </div>
              <div className="divide-y divide-[var(--border-subtle)] text-sm">
                <div className="py-2.5 flex justify-between">
                  <span className="text-[var(--text-secondary)]">Mock Interviews Completed</span>
                  <span className="font-mono-num font-medium">
                    {analytics.qualitativeMetrics.interviewsCompleted}
                  </span>
                </div>
                <div className="py-2.5 flex justify-between">
                  <span className="text-[var(--text-secondary)]">Average Interview Rubric</span>
                  <span className="font-mono-num font-medium">
                    {analytics.qualitativeMetrics.averageInterviewScore !== null
                      ? `${analytics.qualitativeMetrics.averageInterviewScore}/10`
                      : "—"}
                  </span>
                </div>
                <div className="py-2.5 flex justify-between">
                  <span className="text-[var(--text-secondary)]">Project Defence Panels</span>
                  <span className="font-mono-num font-medium">
                    {analytics.qualitativeMetrics.projectDefencesCompleted}
                    {analytics.qualitativeMetrics.averageDefenceScore !== null
                      ? ` (${analytics.qualitativeMetrics.averageDefenceScore}/10)`
                      : ""}
                  </span>
                </div>
                <div className="py-2.5 flex justify-between">
                  <span className="text-[var(--text-secondary)]">Reviewed HR STAR Stories</span>
                  <span className="font-mono-num font-medium">
                    {analytics.qualitativeMetrics.hrStoriesReviewed}
                  </span>
                </div>
              </div>
            </section>
          </div>

          <section className="pp-surface rounded-xl p-6 space-y-3">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
              Improvement Recommendations
            </h2>
            <ul className="text-sm text-[var(--text-secondary)] space-y-1.5 pl-4 m-0 list-disc">
              {analytics.recommendations.map((rec, i) => (
                <li key={i}>{rec}</li>
              ))}
            </ul>
            <div className="pt-3 border-t border-[var(--border-subtle)] text-xs text-[var(--text-muted)] space-y-1">
              <p className="m-0">{analytics.rubric.methodology}</p>
              <p className="m-0 font-medium">{analytics.rubric.disclaimer}</p>
            </div>
          </section>
        </div>
      )}

      {activeTab === "sessions" &&
        (sessions.length === 0 ? (
          <div className="pp-surface rounded-xl p-10 text-center max-w-lg mx-auto space-y-3">
            <h2 className="text-base font-semibold">No saved interview reports yet</h2>
            <p className="text-sm text-[var(--text-secondary)]">
              Completed mock interviews are automatically stored privately here so you can review
              feedback and download PDF summaries anytime.
            </p>
            <div className="pt-2">
              <Link to="/app/interviews" className="pp-btn-primary">
                Start a Practice Round
                <ArrowRight className="w-4 h-4" />
              </Link>
            </div>
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
            <div className="lg:col-span-4 space-y-2">
              <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)] px-1 pb-1">
                Session History ({sessions.length})
              </div>
              <div className="divide-y divide-[var(--border-subtle)] border-t border-b border-[var(--border-subtle)] max-h-[65vh] overflow-y-auto">
                {sessions.map((session) => {
                  const isActive = selected?.id === session.id;
                  return (
                    <button
                      key={session.id}
                      type="button"
                      onClick={() => handleSelect(session.id)}
                      className={`w-full text-left py-3.5 px-3 transition-colors cursor-pointer ${
                        isActive
                          ? "bg-[var(--accent-primary-soft)]"
                          : "hover:bg-[var(--bg-subtle)]/60"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-sm font-medium truncate">{session.role}</span>
                        <span className="font-mono-num text-xs font-semibold text-[var(--accent-primary)] shrink-0">
                          {session.averageScore !== null ? `${session.averageScore}/10` : "—"}
                        </span>
                      </div>
                      <div className="mt-1 text-xs text-[var(--text-muted)] flex flex-wrap gap-1.5">
                        <span className="capitalize">{session.category.replace("_", " ")}</span>
                        <span>•</span>
                        <span className="uppercase">{session.mode}</span>
                        {session.createdAt && (
                          <>
                            <span>•</span>
                            <span>{new Date(session.createdAt).toLocaleDateString()}</span>
                          </>
                        )}
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="lg:col-span-8">
              {loadingDetail || !selected ? (
                <div className="pp-surface rounded-xl p-10 flex items-center justify-center">
                  <Loader2 className="w-5 h-5 animate-spin text-[var(--accent-primary)]" />
                </div>
              ) : (
                <div className="pp-surface rounded-xl p-6 sm:p-8 space-y-6">
                  <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[var(--border-subtle)] pb-5">
                    <div>
                      <div className="text-xs text-[var(--text-muted)] capitalize mb-1">
                        {selected.category.replace("_", " ")} • {selected.mode.toUpperCase()} •{" "}
                        {selected.difficulty}
                      </div>
                      <h2 className="text-xl font-semibold">{selected.role}</h2>
                      <p className="text-xs text-[var(--text-muted)] mt-1">
                        {selected.createdAt ? new Date(selected.createdAt).toLocaleString() : ""} •{" "}
                        {selected.answers.length} question(s) •{" "}
                        {Math.floor(selected.durationSeconds / 60)}m {selected.durationSeconds % 60}s
                      </p>
                    </div>

                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() =>
                          exportInterviewReportPdf({
                            role: selected.role,
                            category: selected.category,
                            mode: selected.mode,
                            difficulty: selected.difficulty,
                            candidateName: user?.fullName,
                            overallFeedback: selected.overallFeedback || "",
                            averageScore: selected.averageScore,
                            answers: selected.answers,
                            createdAt: selected.createdAt,
                          })
                        }
                        className="pp-btn-primary text-xs py-2 px-3"
                      >
                        <Download className="w-3.5 h-3.5" />
                        Export PDF
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDelete(selected.id)}
                        className="pp-btn-ghost text-xs py-2 px-2.5 text-[var(--status-danger)]"
                        aria-label="Delete session"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>

                  {selected.overallFeedback && (
                    <div className="space-y-2 pb-5 border-b border-[var(--border-subtle)]">
                      <div className="flex items-center justify-between">
                        <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                          Summary
                        </h3>
                        <span className="font-mono-num text-sm font-semibold text-[var(--accent-primary)]">
                          {selected.averageScore !== null ? `${selected.averageScore} / 10` : "—"}
                        </span>
                      </div>
                      <div className="text-sm text-[var(--text-secondary)] whitespace-pre-wrap leading-relaxed">
                        {selected.overallFeedback}
                      </div>
                    </div>
                  )}

                  <div className="space-y-6">
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                      Questions &amp; Evaluation
                    </h3>
                    {selected.answers.map((ans) => (
                      <div
                        key={ans.id || ans.questionIndex}
                        className="pb-6 border-b border-[var(--border-subtle)] last:border-0 last:pb-0 space-y-3"
                      >
                        <div className="flex items-start justify-between gap-3">
                          <div className="text-sm font-medium leading-relaxed">
                            {ans.questionIndex}. {ans.question}
                          </div>
                          {ans.score !== null && (
                            <span className="font-mono-num text-xs font-semibold text-[var(--accent-primary)] shrink-0">
                              {ans.score}/10
                            </span>
                          )}
                        </div>
                        {ans.transcript && (
                          <div className="pl-3.5 border-l-2 border-[var(--border-strong)] text-xs text-[var(--text-secondary)] leading-relaxed">
                            {ans.transcript}
                          </div>
                        )}
                        <div className="text-xs text-[var(--text-secondary)] whitespace-pre-wrap leading-relaxed">
                          {ans.feedback}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        ))}
    </div>
  );
}
