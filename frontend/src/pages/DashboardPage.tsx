import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  CheckCircle2,
  ChevronDown,
  Circle,
  Play,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { apiFetch } from "../lib/api";
import type { DashboardData } from "../types";

export function DashboardPage() {
  const { user } = useAuth();
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showDetails, setShowDetails] = useState(false);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const res = await apiFetch<{ status: string; dashboard: DashboardData }>(
          "/api/v1/dashboard"
        );
        if (active) setData(res.dashboard);
      } catch {
        if (active) setError("Could not load your preparation summary.");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, []);

  const firstName = (user?.fullName || "").trim().split(/\s+/)[0] || "Student";
  const profile = user?.profile;

  if (loading) {
    return (
      <div className="max-w-4xl mx-auto space-y-8">
        <div className="pp-skeleton h-14 w-72" />
        <div className="pp-skeleton h-24 w-full rounded-xl" />
        <div className="pp-skeleton h-40 w-full rounded-xl" />
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="max-w-4xl mx-auto pp-surface rounded-xl p-8 text-center">
        <p className="text-sm text-[var(--status-danger)]">
          {error || "Unable to load your dashboard right now."}
        </p>
      </div>
    );
  }

  const m = data.metrics;
  const nextTask = data.todayTasks.find((t) => !t.completed) || data.todayTasks[0];
  const maxWeeklySessions = Math.max(1, ...data.weeklyProgress.map((d) => d.sessions));

  return (
    <div className="max-w-4xl mx-auto space-y-10 pp-fade-in">
      <section className="flex flex-col sm:flex-row sm:items-end justify-between gap-5 pb-6 border-b border-[var(--border-subtle)]">
        <div className="space-y-1.5">
          <h1 className="font-editorial text-3xl sm:text-4xl">
            {`Welcome back, ${firstName}.`}
          </h1>
          <p className="text-sm text-[var(--text-secondary)]">
            {profile?.targetRole
              ? `Preparing for ${profile.targetRole}${profile.branch ? ` • ${profile.branch}` : ""}`
              : "Your quiet space to practise interviews and track placement readiness."}
          </p>
        </div>

        <Link to="/app/interviews" className="pp-btn-primary self-start sm:self-auto">
          <Play className="w-4 h-4" />
          {data.hasActivity ? "Continue Practising" : "Start First Interview"}
        </Link>
      </section>

      <section aria-label="Preparation progress" className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
            Where you are
          </h2>
          {!user?.onboardingCompleted && (
            <Link
              to="/onboarding"
              className="text-xs font-medium text-[var(--accent-primary)] hover:underline"
            >
              Finish student profile →
            </Link>
          )}
        </div>

        <div className="pp-surface rounded-xl grid grid-cols-1 sm:grid-cols-3 divide-y sm:divide-y-0 sm:divide-x divide-[var(--border-subtle)]">
          <div className="p-5">
            <div className="text-xs text-[var(--text-muted)]">Readiness Score</div>
            <div className="mt-1.5 flex items-baseline gap-1.5">
              <span className="font-mono-num text-2xl font-semibold text-[var(--accent-primary)]">
                {m.readinessScore !== null ? m.readinessScore : "—"}
              </span>
              {m.readinessScore !== null && (
                <span className="text-xs font-mono-num text-[var(--text-muted)]">/ 100</span>
              )}
            </div>
            <p className="mt-1 text-xs text-[var(--text-secondary)]">
              {m.readinessScore !== null
                ? "Based on completed rounds"
                : "Complete one round to establish"}
            </p>
          </div>

          <div className="p-5">
            <div className="text-xs text-[var(--text-muted)]">Completed Rounds</div>
            <div className="mt-1.5 font-mono-num text-2xl font-semibold">
              {m.interviewsCompleted}
            </div>
            <p className="mt-1 text-xs text-[var(--text-secondary)]">
              {m.streakDays > 0
                ? `${m.streakDays}-day active streak`
                : "Practice sessions saved privately"}
            </p>
          </div>

          <div className="p-5">
            <div className="text-xs text-[var(--text-muted)]">Average Score</div>
            <div className="mt-1.5 flex items-baseline gap-1.5">
              <span className="font-mono-num text-2xl font-semibold">
                {m.averagePerformance !== null ? m.averagePerformance : "—"}
              </span>
              {m.averagePerformance !== null && (
                <span className="text-xs font-mono-num text-[var(--text-muted)]">/ 10</span>
              )}
            </div>
            <p className="mt-1 text-xs text-[var(--text-secondary)]">
              {m.averagePerformance !== null
                ? "Across all scored answers"
                : "Appears after your first session"}
            </p>
          </div>
        </div>
      </section>

      <section aria-label="Recommended next activity" className="space-y-4">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
          What to practise next
        </h2>

        {nextTask && (
          <div className="pp-surface rounded-xl p-5 sm:p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="text-xs font-medium text-[var(--accent-primary)]">
                Recommended next step
              </div>
              <div className="text-base font-semibold">{nextTask.title}</div>
              <p className="text-sm text-[var(--text-secondary)]">{nextTask.description}</p>
            </div>
            <Link to={nextTask.route} className="pp-btn-secondary shrink-0 self-start sm:self-auto">
              Open
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        )}

        <div className="divide-y divide-[var(--border-subtle)] border-t border-b border-[var(--border-subtle)]">
          {data.todayTasks.map((task) => (
            <Link
              key={task.id}
              to={task.route}
              className="py-3.5 flex items-center justify-between gap-4 hover:bg-[var(--bg-subtle)]/50 px-2 -mx-2 rounded-lg transition-colors"
            >
              <div className="flex items-center gap-3 min-w-0">
                {task.completed ? (
                  <CheckCircle2 className="w-4 h-4 shrink-0 text-[var(--status-success)]" />
                ) : (
                  <Circle className="w-4 h-4 shrink-0 text-[var(--text-muted)]" />
                )}
                <span
                  className={`text-sm truncate ${
                    task.completed
                      ? "line-through text-[var(--text-muted)]"
                      : "text-[var(--text-primary)] font-medium"
                  }`}
                >
                  {task.title}
                </span>
              </div>
              <span className="text-xs text-[var(--text-muted)] shrink-0">{task.category}</span>
            </Link>
          ))}
        </div>
      </section>

      <section aria-label="Recent activity" className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
            Recent activity
          </h2>
          {data.recentSessions.length > 0 && (
            <Link
              to="/app/reports"
              className="text-xs font-medium text-[var(--accent-primary)] hover:underline"
            >
              All reports →
            </Link>
          )}
        </div>

        {data.recentSessions.length === 0 ? (
          <div className="pp-surface rounded-xl p-8 text-center space-y-2.5">
            <div className="text-sm font-semibold">No practice sessions yet</div>
            <p className="text-sm text-[var(--text-secondary)] max-w-md mx-auto">
              Run a short 1- or 3-question interview in text, audio, or video mode. Your full
              transcript and rubric feedback will show up here automatically.
            </p>
            <div className="pt-2">
              <Link to="/app/interviews" className="pp-btn-primary text-xs">
                Start a Practice Round
                <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>
          </div>
        ) : (
          <div className="divide-y divide-[var(--border-subtle)] border-t border-b border-[var(--border-subtle)]">
            {data.recentSessions.slice(0, 4).map((session) => (
              <Link
                key={session.id}
                to={`/app/reports?session=${session.id}`}
                className="py-3.5 flex items-center justify-between gap-4 hover:bg-[var(--bg-subtle)]/50 px-2 -mx-2 rounded-lg transition-colors"
              >
                <div className="min-w-0">
                  <div className="text-sm font-medium truncate">{session.role}</div>
                  <div className="text-xs text-[var(--text-muted)] mt-0.5 flex flex-wrap gap-2">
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
                </div>
                <div className="flex items-center gap-3 shrink-0">
                  <span className="font-mono-num text-sm font-semibold text-[var(--accent-primary)]">
                    {session.averageScore !== null ? `${session.averageScore}/10` : "—"}
                  </span>
                  <ArrowRight className="w-4 h-4 text-[var(--text-muted)]" />
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>

      <section className="pt-2">
        <button
          type="button"
          onClick={() => setShowDetails((prev) => !prev)}
          aria-expanded={showDetails}
          className="pp-btn-ghost text-sm text-[var(--text-secondary)] px-0 hover:bg-transparent hover:text-[var(--text-primary)]"
        >
          <ChevronDown
            className={`w-4 h-4 transition-transform ${showDetails ? "rotate-180" : ""}`}
          />
          {showDetails ? "Hide detailed analytics" : "Explore detailed analytics"}
        </button>

        {showDetails && (
          <div className="mt-4 pp-surface rounded-xl p-6 space-y-6 pp-fade-in">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pb-5 border-b border-[var(--border-subtle)]">
              <div>
                <div className="text-xs text-[var(--text-muted)]">Technical Score</div>
                <div className="font-mono-num text-lg font-semibold mt-0.5">
                  {m.technicalScore !== null ? `${m.technicalScore}/10` : "Not attempted"}
                </div>
              </div>
              <div>
                <div className="text-xs text-[var(--text-muted)]">Spoken Communication</div>
                <div className="font-mono-num text-lg font-semibold mt-0.5">
                  {m.communicationScore !== null ? `${m.communicationScore}/10` : "Not attempted"}
                </div>
              </div>
              <div>
                <div className="text-xs text-[var(--text-muted)]">HR & Behavioral</div>
                <div className="font-mono-num text-lg font-semibold mt-0.5">
                  {m.hrScore !== null ? `${m.hrScore}/10` : "Not attempted"}
                </div>
              </div>
            </div>

            <div className="space-y-3">
              <div className="flex items-center justify-between text-xs">
                <span className="font-medium text-[var(--text-primary)]">Last 7 days activity</span>
                <span className="font-mono-num text-[var(--text-muted)]">
                  {data.weeklyProgress.reduce((acc, d) => acc + d.sessions, 0)} completed
                </span>
              </div>
              <div className="grid grid-cols-7 gap-2 items-end h-28 pt-2">
                {data.weeklyProgress.map((day) => {
                  const pct =
                    day.sessions > 0 ? Math.max(20, (day.sessions / maxWeeklySessions) * 100) : 6;
                  return (
                    <div key={day.date} className="flex flex-col items-center gap-1.5 h-full justify-end">
                      <div className="w-full max-w-[30px] flex-1 flex items-end">
                        <div
                          title={`${day.date}: ${day.sessions} session(s)`}
                          className={`w-full rounded-t ${
                            day.sessions > 0 ? "bg-[var(--accent-primary)]" : "bg-[var(--bg-muted)]"
                          }`}
                          style={{ height: `${pct}%` }}
                        />
                      </div>
                      <span className="text-[11px] text-[var(--text-muted)]">{day.label}</span>
                    </div>
                  );
                })}
              </div>
            </div>

            {data.weakAreas.length > 0 && (
              <div className="pt-4 border-t border-[var(--border-subtle)] space-y-2.5">
                <div className="text-xs font-medium text-[var(--accent-amber)]">
                  Focus areas (averaging below 7.0/10)
                </div>
                {data.weakAreas.map((area) => (
                  <div
                    key={area.topic}
                    className="flex flex-col sm:flex-row sm:items-center justify-between gap-1 text-sm"
                  >
                    <span className="font-medium">{area.topic}</span>
                    <span className="text-xs text-[var(--text-secondary)]">
                      {area.averageScore}/10 avg — {area.recommendation}
                    </span>
                  </div>
                ))}
              </div>
            )}

            <p className="text-xs text-[var(--text-muted)] pt-2 border-t border-[var(--border-subtle)]">
              {data.rubricNote}
            </p>
          </div>
        )}
      </section>
    </div>
  );
}
