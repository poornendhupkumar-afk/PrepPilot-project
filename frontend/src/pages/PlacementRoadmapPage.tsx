import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  ArrowRight,
  Calendar,
  CheckCircle2,
  Circle,
  Loader2,
  RefreshCw,
  SlidersHorizontal,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { apiFetch, ApiError } from "../lib/api";

interface RoadmapTaskItem {
  id: string;
  weekNumber: number;
  dueDate: string;
  title: string;
  description: string;
  category: string;
  route: string;
  durationMinutes: number;
  priority: string;
  adaptationReason: string | null;
  completed: boolean;
}

interface RoadmapPayload {
  roadmap: {
    id: string;
    targetRole: string;
    targetCompanies: string[];
    expectedPlacementDate: string;
    dailyStudyMinutes: number;
    currentLevel: string;
    focusTopics: string[];
    adaptationSummary: string;
  };
  stats: {
    totalTasks: number;
    completedTasks: number;
    completionPct: number;
    missedCount: number;
    dueTodayCount: number;
    weeklyGoals: Array<{ week: number; total: number; completed: number; pct: number }>;
  };
  missedTasks: RoadmapTaskItem[];
  revisionReminders: RoadmapTaskItem[];
  tasks: RoadmapTaskItem[];
}

export function PlacementRoadmapPage() {
  const { user } = useAuth();
  const { notify } = useToast();
  const profile = user?.profile;

  const [data, setData] = useState<RoadmapPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [adapting, setAdapting] = useState(false);

  const [targetRole, setTargetRole] = useState(profile?.targetRole || "Software Developer");
  const [targetCompanies, setTargetCompanies] = useState(
    (profile?.targetCompanies || []).join(", ")
  );
  const [expectedDate, setExpectedDate] = useState("");
  const [dailyMinutes, setDailyMinutes] = useState(profile?.dailyStudyMinutes || 60);
  const [currentLevel, setCurrentLevel] = useState("intermediate");
  const [focusTopics, setFocusTopics] = useState("DSA, DBMS, Operating Systems");
  const [activeWeek, setActiveWeek] = useState<number | "all">("all");

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const res = await apiFetch<{ exists: boolean; data: RoadmapPayload | null }>(
          "/api/v1/roadmap"
        );
        if (!active) return;
        if (res.exists && res.data) {
          setData(res.data);
          setTargetRole(res.data.roadmap.targetRole);
          setTargetCompanies(res.data.roadmap.targetCompanies.join(", "));
          setExpectedDate(res.data.roadmap.expectedPlacementDate || "");
          setDailyMinutes(res.data.roadmap.dailyStudyMinutes);
          setCurrentLevel(res.data.roadmap.currentLevel);
          setFocusTopics(res.data.roadmap.focusTopics.join(", "));
        } else {
          setEditing(true);
        }
      } catch {
        if (active) notify("Could not load your placement roadmap.", "error");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [notify]);

  async function handleConfigure(e: FormEvent) {
    e.preventDefault();
    setSaving(true);
    try {
      const res = await apiFetch<{ data: RoadmapPayload }>("/api/v1/roadmap/configure", {
        method: "POST",
        body: JSON.stringify({
          targetRole,
          targetCompanies,
          expectedPlacementDate: expectedDate,
          dailyStudyMinutes: dailyMinutes,
          currentLevel,
          focusTopics,
        }),
      });
      setData(res.data);
      setEditing(false);
      notify("Personalized study roadmap generated from your goals and performance.", "success");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not generate roadmap.", "error");
    } finally {
      setSaving(false);
    }
  }

  async function handleAdapt() {
    setAdapting(true);
    try {
      const res = await apiFetch<{ data: RoadmapPayload }>("/api/v1/roadmap/adapt", {
        method: "POST",
      });
      setData(res.data);
      notify("Roadmap adapted to your latest quiz, interview, and JD gap signals.", "success");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not adapt roadmap.", "error");
    } finally {
      setAdapting(false);
    }
  }

  async function handleToggleTask(task: RoadmapTaskItem) {
    try {
      const res = await apiFetch<{ data: RoadmapPayload }>(`/api/v1/roadmap/tasks/${task.id}`, {
        method: "PATCH",
        body: JSON.stringify({ completed: !task.completed }),
      });
      setData(res.data);
    } catch {
      notify("Could not update task.", "error");
    }
  }

  if (loading) {
    return (
      <div className="max-w-5xl mx-auto space-y-6">
        <div className="pp-skeleton h-12 w-64" />
        <div className="pp-skeleton h-72 w-full rounded-xl" />
      </div>
    );
  }

  const visibleTasks = (data?.tasks || []).filter(
    (t) => activeWeek === "all" || t.weekNumber === activeWeek
  );

  return (
    <div className="max-w-5xl mx-auto space-y-8 pp-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 pb-6 border-b border-[var(--border-subtle)]">
        <div className="space-y-1.5">
          <h1 className="font-editorial text-3xl sm:text-4xl">Adaptive Placement Roadmap</h1>
          <p className="text-sm text-[var(--text-secondary)] max-w-2xl">
            Daily and weekly preparation tasks tailored to your placement timeline and automatically
            adjusted when quizzes, interviews, or JD checks expose weak areas.
          </p>
        </div>

        {data && !editing && (
          <div className="flex flex-wrap items-center gap-2 self-start sm:self-auto">
            <button
              type="button"
              disabled={adapting}
              onClick={handleAdapt}
              className="pp-btn-secondary text-xs py-2 px-3"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${adapting ? "animate-spin" : ""}`} />
              Adapt to Latest Scores
            </button>
            <button
              type="button"
              onClick={() => setEditing(true)}
              className="pp-btn-ghost text-xs py-2 px-3"
            >
              <SlidersHorizontal className="w-3.5 h-3.5" />
              Edit Plan
            </button>
          </div>
        )}
      </div>

      {editing ? (
        <form
          onSubmit={handleConfigure}
          className="max-w-2xl mx-auto pp-surface rounded-xl p-6 sm:p-8 space-y-5"
        >
          <div>
            <h2 className="text-lg font-semibold">Configure your study plan</h2>
            <p className="text-xs text-[var(--text-muted)] mt-0.5">
              PrepPilot merges these targets with your real quiz scores, interview categories, and
              resume skill gaps.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="rm-role" className="block text-sm font-medium mb-1">
                Target job role
              </label>
              <input
                id="rm-role"
                required
                value={targetRole}
                onChange={(e) => setTargetRole(e.target.value)}
                className="pp-input"
              />
            </div>

            <div>
              <label htmlFor="rm-date" className="block text-sm font-medium mb-1">
                Expected placement date
              </label>
              <input
                id="rm-date"
                type="date"
                value={expectedDate}
                onChange={(e) => setExpectedDate(e.target.value)}
                className="pp-input"
              />
            </div>

            <div>
              <label htmlFor="rm-mins" className="block text-sm font-medium mb-1">
                Daily available study time
              </label>
              <select
                id="rm-mins"
                value={dailyMinutes}
                onChange={(e) => setDailyMinutes(Number(e.target.value))}
                className="pp-input"
              >
                <option value={30}>30 minutes / day</option>
                <option value={60}>60 minutes / day</option>
                <option value={90}>90 minutes / day</option>
                <option value={120}>2 hours / day</option>
                <option value={180}>3 hours / day</option>
              </select>
            </div>

            <div>
              <label htmlFor="rm-lvl" className="block text-sm font-medium mb-1">
                Current skill level
              </label>
              <select
                id="rm-lvl"
                value={currentLevel}
                onChange={(e) => setCurrentLevel(e.target.value)}
                className="pp-input"
              >
                <option value="beginner">Beginner (Building fundamentals)</option>
                <option value="intermediate">Intermediate (Practising rounds)</option>
                <option value="advanced">Advanced (Polishing depth &amp; speed)</option>
              </select>
            </div>

            <div className="sm:col-span-2">
              <label htmlFor="rm-companies" className="block text-sm font-medium mb-1">
                Target companies (optional, comma-separated)
              </label>
              <input
                id="rm-companies"
                value={targetCompanies}
                onChange={(e) => setTargetCompanies(e.target.value)}
                placeholder="e.g., Zoho, TCS Digital, Product Startups"
                className="pp-input"
              />
            </div>

            <div className="sm:col-span-2">
              <label htmlFor="rm-topics" className="block text-sm font-medium mb-1">
                Topics requiring extra attention (comma-separated)
              </label>
              <input
                id="rm-topics"
                value={focusTopics}
                onChange={(e) => setFocusTopics(e.target.value)}
                placeholder="e.g., DBMS, Dynamic Programming, System Design"
                className="pp-input"
              />
            </div>
          </div>

          <div className="pt-2 flex justify-end gap-2">
            {data && (
              <button type="button" onClick={() => setEditing(false)} className="pp-btn-ghost">
                Cancel
              </button>
            )}
            <button type="submit" disabled={saving} className="pp-btn-primary">
              {saving ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Building Roadmap...
                </>
              ) : (
                "Generate Adaptive Roadmap"
              )}
            </button>
          </div>
        </form>
      ) : data ? (
        <div className="space-y-8">
          <div className="pp-surface rounded-xl grid grid-cols-1 sm:grid-cols-3 divide-y sm:divide-y-0 sm:divide-x divide-[var(--border-subtle)]">
            <div className="p-5">
              <div className="text-xs text-[var(--text-muted)]">Goal Completion</div>
              <div className="mt-1 font-mono-num text-2xl font-semibold text-[var(--accent-primary)]">
                {data.stats.completionPct}%
              </div>
              <div className="text-xs text-[var(--text-secondary)] mt-0.5">
                {data.stats.completedTasks} of {data.stats.totalTasks} tasks completed
              </div>
            </div>

            <div className="p-5">
              <div className="text-xs text-[var(--text-muted)]">Study Cadence</div>
              <div className="mt-1 font-mono-num text-2xl font-semibold">
                {data.roadmap.dailyStudyMinutes}m / day
              </div>
              <div className="text-xs text-[var(--text-secondary)] mt-0.5 truncate">
                {data.roadmap.targetRole}
                {data.roadmap.expectedPlacementDate
                  ? ` • Target ${data.roadmap.expectedPlacementDate}`
                  : ""}
              </div>
            </div>

            <div className="p-5">
              <div className="text-xs text-[var(--text-muted)]">Overdue / Missed</div>
              <div className="mt-1 font-mono-num text-2xl font-semibold">
                {data.stats.missedCount}
              </div>
              <div className="text-xs text-[var(--text-secondary)] mt-0.5">
                {data.stats.dueTodayCount} task(s) scheduled for today
              </div>
            </div>
          </div>

          {data.roadmap.adaptationSummary && (
            <div className="p-4 rounded-xl bg-[var(--accent-primary-soft)] border border-[var(--accent-primary-border)] text-xs text-[var(--accent-primary-ink)] leading-relaxed">
              <strong>Performance Adaptation: </strong>
              {data.roadmap.adaptationSummary}
            </div>
          )}

          {data.missedTasks.length > 0 && (
            <div className="p-4 rounded-xl bg-[var(--accent-amber-soft)] border border-[var(--accent-amber-border)] text-xs flex items-start gap-2.5">
              <AlertCircle className="w-4 h-4 text-[var(--accent-amber)] shrink-0 mt-0.5" />
              <div>
                <strong>{data.missedTasks.length} missed task(s) need catch-up:</strong>{" "}
                {data.missedTasks.map((t) => t.title).join(" • ")}
              </div>
            </div>
          )}

          <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setActiveWeek("all")}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium border cursor-pointer ${
                    activeWeek === "all"
                      ? "bg-[var(--accent-primary-soft)] border-[var(--accent-primary)] text-[var(--accent-primary-ink)]"
                      : "bg-[var(--bg-surface)] border-[var(--border-subtle)] text-[var(--text-secondary)]"
                  }`}
                >
                  All Weeks ({data.tasks.length})
                </button>
                {data.stats.weeklyGoals.map((wg) => (
                  <button
                    key={wg.week}
                    type="button"
                    onClick={() => setActiveWeek(wg.week)}
                    className={`px-3 py-1.5 rounded-lg text-xs font-medium border cursor-pointer ${
                      activeWeek === wg.week
                        ? "bg-[var(--accent-primary-soft)] border-[var(--accent-primary)] text-[var(--accent-primary-ink)]"
                        : "bg-[var(--bg-surface)] border-[var(--border-subtle)] text-[var(--text-secondary)]"
                    }`}
                  >
                    Week {wg.week} ({wg.completed}/{wg.total})
                  </button>
                ))}
              </div>
            </div>

            <div className="divide-y divide-[var(--border-subtle)] border-t border-b border-[var(--border-subtle)]">
              {visibleTasks.map((task) => (
                <div
                  key={task.id}
                  className="py-4 flex flex-col sm:flex-row sm:items-start justify-between gap-3"
                >
                  <div className="flex items-start gap-3 min-w-0 flex-1">
                    <button
                      type="button"
                      onClick={() => handleToggleTask(task)}
                      aria-label={task.completed ? "Mark incomplete" : "Mark completed"}
                      className="mt-0.5 text-[var(--text-muted)] hover:text-[var(--accent-primary)] cursor-pointer shrink-0"
                    >
                      {task.completed ? (
                        <CheckCircle2 className="w-5 h-5 text-[var(--status-success)]" />
                      ) : (
                        <Circle className="w-5 h-5" />
                      )}
                    </button>
                    <div className="space-y-1 min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span
                          className={`text-sm font-medium ${
                            task.completed ? "line-through text-[var(--text-muted)]" : ""
                          }`}
                        >
                          {task.title}
                        </span>
                        {task.priority === "high" && !task.completed && (
                          <span className="pp-badge pp-badge-amber text-[11px]">High Priority</span>
                        )}
                      </div>
                      <p className="text-xs text-[var(--text-secondary)] m-0 leading-relaxed">
                        {task.description}
                      </p>
                      <div className="flex flex-wrap items-center gap-3 text-[11px] text-[var(--text-muted)] pt-0.5">
                        <span className="inline-flex items-center gap-1 font-mono-num">
                          <Calendar className="w-3 h-3" />
                          Due {task.dueDate}
                        </span>
                        <span className="font-mono-num">{task.durationMinutes} min</span>
                        <span className="capitalize">{task.category.replace("_", " ")}</span>
                        {task.adaptationReason && <span>• {task.adaptationReason}</span>}
                      </div>
                    </div>
                  </div>

                  <Link
                    to={task.route}
                    className="pp-btn-secondary text-xs py-1.5 px-3 self-start shrink-0"
                  >
                    Open
                    <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                </div>
              ))}
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
