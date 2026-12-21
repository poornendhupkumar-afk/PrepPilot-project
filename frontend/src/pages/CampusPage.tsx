import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Building2,
  Loader2,
  Plus,
  ShieldCheck,
  Trophy,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { apiFetch, ApiError } from "../lib/api";

interface CollegeInfo {
  id: string;
  name: string;
  code: string;
  city: string;
  domain: string;
}

interface CompanyPack {
  slug: string;
  company: string;
  role: string;
  branches: string[];
  difficulty: string;
  focusTopics: string[];
  summary: string;
  recommendedRoute: string;
}

interface DriveItem {
  id: string;
  collegeId: string | null;
  collegeName: string;
  title: string;
  companyName: string;
  driveType: string;
  targetBranches: string[];
  role: string;
  category: string;
  difficulty: string;
  questionCount: number;
  description: string;
  scheduledDate: string;
  enrolledCount: number;
  myEnrollment: {
    id: string;
    status: string;
    score: number | null;
    optInLeaderboard: boolean;
  } | null;
}

interface LeaderboardEntry {
  rank: number;
  displayName: string;
  branch: string;
  score: number;
}

interface CoordinatorAnalytics {
  college: CollegeInfo | null;
  aggregate: {
    totalStudents: number;
    activeLast14Days: number;
    totalInterviewsCompleted: number;
    totalQuizzesCompleted: number;
    averageInterviewScore: number | null;
    averageQuizPct: number | null;
    branchBreakdown: Array<{ branch: string; count: number }>;
    driveStats: Array<{
      id: string;
      title: string;
      enrolledCount: number;
      completedCount: number;
      averageScore: number | null;
    }>;
  };
  privacyNotice: string;
}

export function CampusPage() {
  const { refreshUser } = useAuth();
  const { notify } = useToast();

  const [tab, setTab] = useState<"drives" | "packs" | "college">("drives");
  const [college, setCollege] = useState<CollegeInfo | null>(null);
  const [userRole, setUserRole] = useState("student");
  const [packs, setPacks] = useState<CompanyPack[]>([]);
  const [drives, setDrives] = useState<DriveItem[]>([]);
  const [loading, setLoading] = useState(true);

  const [optInByDrive, setOptInByDrive] = useState<Record<string, boolean>>({});
  const [leaderboard, setLeaderboard] = useState<{
    driveTitle: string;
    entries: LeaderboardEntry[];
  } | null>(null);

  const [joinCode, setJoinCode] = useState("");
  const [regName, setRegName] = useState("");
  const [regCode, setRegCode] = useState("");
  const [regCity, setRegCity] = useState("");
  const [submittingCollege, setSubmittingCollege] = useState(false);

  const [coordAnalytics, setCoordAnalytics] = useState<CoordinatorAnalytics | null>(null);
  const [newDriveTitle, setNewDriveTitle] = useState("");
  const [newDriveCompany, setNewDriveCompany] = useState("");
  const [newDriveRole, setNewDriveRole] = useState("Software Developer");
  const [newDriveCategory, setNewDriveCategory] = useState("technical");
  const [newDriveDifficulty, setNewDriveDifficulty] = useState("Medium");
  const [newDriveBranches, setNewDriveBranches] = useState("CSE, IT, ECE");
  const [newDriveDesc, setNewDriveDesc] = useState("");
  const [creatingDrive, setCreatingDrive] = useState(false);

  const loadOverview = useCallback(async () => {
    try {
      const res = await apiFetch<{
        college: CollegeInfo | null;
        userRole: string;
        companyPacks: CompanyPack[];
        drives: DriveItem[];
      }>("/api/v1/campus/overview");
      setCollege(res.college);
      setUserRole(res.userRole);
      setPacks(res.companyPacks);
      setDrives(res.drives);
      const nextOpt: Record<string, boolean> = {};
      res.drives.forEach((d) => {
        nextOpt[d.id] = d.myEnrollment?.optInLeaderboard ?? false;
      });
      setOptInByDrive(nextOpt);

      if (res.college && (res.userRole === "coordinator" || res.userRole === "admin")) {
        const coord = await apiFetch<CoordinatorAnalytics>("/api/v1/campus/coordinator/analytics");
        setCoordAnalytics(coord);
      } else {
        setCoordAnalytics(null);
      }
    } catch {
      notify("Could not load campus workspace.", "error");
    } finally {
      setLoading(false);
    }
  }, [notify]);

  useEffect(() => {
    loadOverview();
  }, [loadOverview]);

  async function handleEnroll(driveId: string) {
    try {
      await apiFetch(`/api/v1/campus/drives/${driveId}/enroll`, {
        method: "POST",
        body: JSON.stringify({ optInLeaderboard: Boolean(optInByDrive[driveId]) }),
      });
      notify("Drive enrollment updated.", "success");
      await loadOverview();
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not enroll.", "error");
    }
  }

  async function handleRecordScore(driveId: string) {
    try {
      await apiFetch(`/api/v1/campus/drives/${driveId}/complete`, {
        method: "POST",
        body: JSON.stringify({ optInLeaderboard: Boolean(optInByDrive[driveId]) }),
      });
      notify("Latest verified interview score recorded for this drive.", "success");
      await loadOverview();
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not submit drive score.", "error");
    }
  }

  async function handleViewLeaderboard(driveId: string) {
    try {
      const res = await apiFetch<{ driveTitle: string; entries: LeaderboardEntry[] }>(
        `/api/v1/campus/drives/${driveId}/leaderboard`
      );
      setLeaderboard(res);
    } catch {
      notify("Could not load leaderboard.", "error");
    }
  }

  async function handleJoinCollege(e: FormEvent) {
    e.preventDefault();
    setSubmittingCollege(true);
    try {
      await apiFetch("/api/v1/campus/colleges/join", {
        method: "POST",
        body: JSON.stringify({ code: joinCode }),
      });
      setJoinCode("");
      await refreshUser();
      await loadOverview();
      notify("Joined college workspace.", "success");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not join college.", "error");
    } finally {
      setSubmittingCollege(false);
    }
  }

  async function handleRegisterCollege(e: FormEvent) {
    e.preventDefault();
    setSubmittingCollege(true);
    try {
      await apiFetch("/api/v1/campus/colleges/register", {
        method: "POST",
        body: JSON.stringify({ name: regName, code: regCode, city: regCity }),
      });
      setRegName("");
      setRegCode("");
      setRegCity("");
      await refreshUser();
      await loadOverview();
      notify("College workspace registered with Coordinator role.", "success");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not register college.", "error");
    } finally {
      setSubmittingCollege(false);
    }
  }

  async function handleLeaveCollege() {
    try {
      await apiFetch("/api/v1/campus/colleges/leave", { method: "POST" });
      await refreshUser();
      await loadOverview();
      notify("Left college workspace.", "info");
    } catch {
      notify("Could not leave college.", "error");
    }
  }

  async function handleCreateDrive(e: FormEvent) {
    e.preventDefault();
    setCreatingDrive(true);
    try {
      await apiFetch("/api/v1/campus/drives", {
        method: "POST",
        body: JSON.stringify({
          title: newDriveTitle,
          companyName: newDriveCompany || college?.name || "Campus Cell",
          role: newDriveRole,
          category: newDriveCategory,
          difficulty: newDriveDifficulty,
          targetBranches: newDriveBranches,
          description: newDriveDesc,
        }),
      });
      setNewDriveTitle("");
      setNewDriveCompany("");
      setNewDriveDesc("");
      await loadOverview();
      notify("Campus mock drive published for your college.", "success");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not create drive.", "error");
    } finally {
      setCreatingDrive(false);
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

  return (
    <div className="max-w-5xl mx-auto space-y-8 pp-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 pb-6 border-b border-[var(--border-subtle)]">
        <div className="space-y-1.5">
          <h1 className="font-editorial text-3xl sm:text-4xl">Campus &amp; Placement Drives</h1>
          <p className="text-sm text-[var(--text-secondary)] max-w-2xl">
            Company-specific preparation sets, college mock placement drives, opt-in leaderboards,
            and privacy-preserving placement cell analytics.
          </p>
        </div>

        {college && (
          <div className="pp-badge pp-badge-accent self-start sm:self-auto">
            <Building2 className="w-3.5 h-3.5" />
            {college.name} ({college.code})
          </div>
        )}
      </div>

      <div className="flex items-center gap-6 border-b border-[var(--border-subtle)] overflow-x-auto pp-no-scrollbar">
        {(
          [
            ["drives", `Mock Drives (${drives.length})`],
            ["packs", `Company Packs (${packs.length})`],
            ["college", college ? "College Cell" : "Join / Register College"],
          ] as const
        ).map(([key, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => setTab(key)}
            className={`pb-3 text-sm font-medium border-b-2 transition-colors whitespace-nowrap cursor-pointer ${
              tab === key
                ? "border-[var(--accent-primary)] text-[var(--text-primary)]"
                : "border-transparent text-[var(--text-muted)] hover:text-[var(--text-primary)]"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === "drives" && (
        <div className="space-y-6">
          <div className="divide-y divide-[var(--border-subtle)] border-t border-b border-[var(--border-subtle)]">
            {drives.map((drive) => (
              <div key={drive.id} className="py-6 space-y-4">
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="pp-badge pp-badge-accent text-[11px]">
                        {drive.collegeName}
                      </span>
                      <span className="pp-badge text-[11px]">{drive.difficulty}</span>
                      <span className="pp-badge text-[11px] capitalize">
                        {drive.category.replace("_", " ")}
                      </span>
                      <span className="text-xs font-mono-num text-[var(--text-muted)]">
                        {drive.enrolledCount} enrolled
                      </span>
                    </div>
                    <h2 className="text-lg font-semibold">{drive.title}</h2>
                    <p className="text-sm text-[var(--text-secondary)] max-w-2xl">
                      {drive.description}
                    </p>
                    <div className="text-xs text-[var(--text-muted)]">
                      Target branches: {drive.targetBranches.join(", ")} • Role: {drive.role}
                    </div>
                  </div>

                  {drive.myEnrollment?.score !== null && drive.myEnrollment?.score !== undefined && (
                    <div className="text-right shrink-0">
                      <div className="text-xs text-[var(--text-muted)]">Your Score</div>
                      <div className="font-mono-num text-xl font-semibold text-[var(--accent-primary)]">
                        {drive.myEnrollment.score}/10
                      </div>
                    </div>
                  )}
                </div>

                <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                  <label className="inline-flex items-center gap-2 text-xs text-[var(--text-secondary)] cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(optInByDrive[drive.id])}
                      onChange={(e) =>
                        setOptInByDrive((prev) => ({ ...prev, [drive.id]: e.target.checked }))
                      }
                    />
                    Opt in to public drive leaderboard (off by default)
                  </label>

                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() => handleEnroll(drive.id)}
                      className="pp-btn-secondary text-xs py-1.5 px-3"
                    >
                      {drive.myEnrollment ? "Update Opt-In" : "Enroll"}
                    </button>
                    <Link
                      to={`/app/interviews?category=${drive.category}`}
                      className="pp-btn-primary text-xs py-1.5 px-3"
                    >
                      Start Drive Round
                      <ArrowRight className="w-3.5 h-3.5" />
                    </Link>
                    <button
                      type="button"
                      onClick={() => handleRecordScore(drive.id)}
                      className="pp-btn-ghost text-xs py-1.5 px-2.5"
                    >
                      Submit Latest Score
                    </button>
                    <button
                      type="button"
                      onClick={() => handleViewLeaderboard(drive.id)}
                      className="pp-btn-ghost text-xs py-1.5 px-2.5"
                    >
                      <Trophy className="w-3.5 h-3.5" />
                      Leaderboard
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>

          {leaderboard && (
            <div className="pp-surface rounded-xl p-6 space-y-3 pp-fade-in">
              <div className="flex items-center justify-between">
                <div>
                  <div className="text-xs font-semibold uppercase tracking-wider text-[var(--accent-primary)]">
                    Opt-In Leaderboard
                  </div>
                  <h3 className="text-base font-semibold">{leaderboard.driveTitle}</h3>
                </div>
                <button
                  type="button"
                  onClick={() => setLeaderboard(null)}
                  className="pp-btn-ghost text-xs"
                >
                  Close
                </button>
              </div>
              {leaderboard.entries.length === 0 ? (
                <p className="text-xs text-[var(--text-muted)] m-0">
                  No students have opted into the leaderboard for this drive yet.
                </p>
              ) : (
                <div className="divide-y divide-[var(--border-subtle)] border-t border-b border-[var(--border-subtle)]">
                  {leaderboard.entries.map((entry) => (
                    <div key={`${entry.rank}-${entry.displayName}`} className="py-2.5 flex items-center justify-between text-sm">
                      <div className="flex items-center gap-3">
                        <span className="font-mono-num text-xs text-[var(--text-muted)] w-6">
                          #{entry.rank}
                        </span>
                        <span className="font-medium">{entry.displayName}</span>
                        <span className="text-xs text-[var(--text-muted)]">{entry.branch}</span>
                      </div>
                      <span className="font-mono-num font-semibold text-[var(--accent-primary)]">
                        {entry.score}/10
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {tab === "packs" && (
        <div className="divide-y divide-[var(--border-subtle)] border-t border-b border-[var(--border-subtle)]">
          {packs.map((pack) => (
            <div
              key={pack.slug}
              className="py-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
            >
              <div className="space-y-1.5 max-w-2xl">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-base font-semibold">{pack.company}</span>
                  <span className="pp-badge text-[11px]">{pack.difficulty}</span>
                  <span className="text-xs text-[var(--text-muted)]">{pack.branches.join(", ")}</span>
                </div>
                <p className="text-sm text-[var(--text-secondary)] m-0">{pack.summary}</p>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {pack.focusTopics.map((t) => (
                    <span key={t} className="pp-badge text-[11px]">
                      {t}
                    </span>
                  ))}
                </div>
              </div>
              <Link
                to={pack.recommendedRoute}
                className="pp-btn-secondary text-xs py-2 px-3.5 shrink-0 self-start sm:self-center"
              >
                Start Prep Pack
                <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>
          ))}
        </div>
      )}

      {tab === "college" && (
        <div className="space-y-6">
          {!college ? (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <form onSubmit={handleJoinCollege} className="pp-surface rounded-xl p-6 space-y-4">
                <div>
                  <h2 className="text-base font-semibold">Join Your College Workspace</h2>
                  <p className="text-xs text-[var(--text-secondary)] mt-1">
                    Enter your placement cell&apos;s invite code to access college-specific mock
                    drives. Your personal transcripts and resumes stay strictly private.
                  </p>
                </div>
                <div>
                  <label htmlFor="join-code" className="block text-xs font-medium mb-1">
                    College Invite Code
                  </label>
                  <input
                    id="join-code"
                    required
                    value={joinCode}
                    onChange={(e) => setJoinCode(e.target.value)}
                    placeholder="e.g., MEC-2026"
                    className="pp-input uppercase font-mono-num"
                  />
                </div>
                <button type="submit" disabled={submittingCollege} className="pp-btn-primary w-full">
                  {submittingCollege ? <Loader2 className="w-4 h-4 animate-spin" /> : "Join College"}
                </button>
              </form>

              <form onSubmit={handleRegisterCollege} className="pp-surface rounded-xl p-6 space-y-4">
                <div>
                  <h2 className="text-base font-semibold">Register a College Placement Cell</h2>
                  <p className="text-xs text-[var(--text-secondary)] mt-1">
                    For placement coordinators: set up a college workspace to create custom mock
                    drives and view anonymous cohort readiness metrics.
                  </p>
                </div>
                <div className="space-y-3">
                  <div>
                    <label htmlFor="col-name" className="block text-xs font-medium mb-1">
                      College Name
                    </label>
                    <input
                      id="col-name"
                      required
                      value={regName}
                      onChange={(e) => setRegName(e.target.value)}
                      placeholder="e.g., Govt. Model Engineering College"
                      className="pp-input"
                    />
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label htmlFor="col-code" className="block text-xs font-medium mb-1">
                        Invite Code
                      </label>
                      <input
                        id="col-code"
                        required
                        value={regCode}
                        onChange={(e) => setRegCode(e.target.value)}
                        placeholder="MEC-2026"
                        className="pp-input uppercase font-mono-num"
                      />
                    </div>
                    <div>
                      <label htmlFor="col-city" className="block text-xs font-medium mb-1">
                        City (optional)
                      </label>
                      <input
                        id="col-city"
                        value={regCity}
                        onChange={(e) => setRegCity(e.target.value)}
                        placeholder="Kochi"
                        className="pp-input"
                      />
                    </div>
                  </div>
                </div>
                <button type="submit" disabled={submittingCollege} className="pp-btn-secondary w-full">
                  {submittingCollege ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    "Create College Workspace"
                  )}
                </button>
              </form>
            </div>
          ) : (
            <div className="space-y-6">
              <div className="pp-surface rounded-xl p-6 flex flex-wrap items-center justify-between gap-4">
                <div className="space-y-1">
                  <div className="text-xs text-[var(--text-muted)] uppercase">
                    Role: {userRole} • Invite Code:{" "}
                    <span className="font-mono-num font-semibold text-[var(--text-primary)]">
                      {college.code}
                    </span>
                  </div>
                  <h2 className="text-xl font-semibold">{college.name}</h2>
                  {college.city && (
                    <p className="text-xs text-[var(--text-secondary)] m-0">{college.city}</p>
                  )}
                </div>
                <button type="button" onClick={handleLeaveCollege} className="pp-btn-ghost text-xs">
                  Leave Workspace
                </button>
              </div>

              <div className="p-4 rounded-xl bg-[var(--accent-primary-soft)] border border-[var(--accent-primary-border)] text-xs text-[var(--accent-primary-ink)] flex items-start gap-2.5">
                <ShieldCheck className="w-4 h-4 shrink-0 mt-0.5" />
                <span>
                  <strong>Student Privacy Guarantee:</strong> College coordinators never gain access
                  to individual interview transcripts, video/audio recordings, resumes, or personal
                  AI feedback. Only anonymous cohort aggregates are ever visible.
                </span>
              </div>

              {coordAnalytics && (
                <div className="space-y-6">
                  <div className="pp-surface rounded-xl grid grid-cols-2 sm:grid-cols-4 divide-y sm:divide-y-0 sm:divide-x divide-[var(--border-subtle)]">
                    <div className="p-4">
                      <div className="text-xs text-[var(--text-muted)]">Enrolled Students</div>
                      <div className="font-mono-num text-2xl font-semibold mt-1">
                        {coordAnalytics.aggregate.totalStudents}
                      </div>
                    </div>
                    <div className="p-4">
                      <div className="text-xs text-[var(--text-muted)]">Active (14d)</div>
                      <div className="font-mono-num text-2xl font-semibold mt-1">
                        {coordAnalytics.aggregate.activeLast14Days}
                      </div>
                    </div>
                    <div className="p-4">
                      <div className="text-xs text-[var(--text-muted)]">Avg Interview Score</div>
                      <div className="font-mono-num text-2xl font-semibold mt-1 text-[var(--accent-primary)]">
                        {coordAnalytics.aggregate.averageInterviewScore !== null
                          ? `${coordAnalytics.aggregate.averageInterviewScore}/10`
                          : "—"}
                      </div>
                    </div>
                    <div className="p-4">
                      <div className="text-xs text-[var(--text-muted)]">Avg Quiz Accuracy</div>
                      <div className="font-mono-num text-2xl font-semibold mt-1">
                        {coordAnalytics.aggregate.averageQuizPct !== null
                          ? `${coordAnalytics.aggregate.averageQuizPct}%`
                          : "—"}
                      </div>
                    </div>
                  </div>

                  <form onSubmit={handleCreateDrive} className="pp-surface rounded-xl p-6 space-y-4">
                    <h3 className="text-base font-semibold flex items-center gap-2">
                      <Plus className="w-4 h-4 text-[var(--accent-primary)]" />
                      Create College Mock Placement Drive
                    </h3>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                      <div className="sm:col-span-2">
                        <label htmlFor="cd-title" className="block text-xs font-medium mb-1">
                          Drive Title
                        </label>
                        <input
                          id="cd-title"
                          required
                          value={newDriveTitle}
                          onChange={(e) => setNewDriveTitle(e.target.value)}
                          placeholder="e.g., MEC Pre-Placement Technical Mock — Batch 2027"
                          className="pp-input"
                        />
                      </div>
                      <div>
                        <label htmlFor="cd-company" className="block text-xs font-medium mb-1">
                          Simulated Company / Organizer
                        </label>
                        <input
                          id="cd-company"
                          value={newDriveCompany}
                          onChange={(e) => setNewDriveCompany(e.target.value)}
                          placeholder="e.g., TCS Digital Mock"
                          className="pp-input"
                        />
                      </div>
                      <div>
                        <label htmlFor="cd-role" className="block text-xs font-medium mb-1">
                          Target Role
                        </label>
                        <input
                          id="cd-role"
                          value={newDriveRole}
                          onChange={(e) => setNewDriveRole(e.target.value)}
                          className="pp-input"
                        />
                      </div>
                      <div>
                        <label htmlFor="cd-cat" className="block text-xs font-medium mb-1">
                          Category
                        </label>
                        <select
                          id="cd-cat"
                          value={newDriveCategory}
                          onChange={(e) => setNewDriveCategory(e.target.value)}
                          className="pp-input"
                        >
                          <option value="technical">Technical</option>
                          <option value="hr">HR</option>
                          <option value="behavioral">Behavioral</option>
                          <option value="stress_test">Stress Test</option>
                        </select>
                      </div>
                      <div>
                        <label htmlFor="cd-diff" className="block text-xs font-medium mb-1">
                          Difficulty
                        </label>
                        <select
                          id="cd-diff"
                          value={newDriveDifficulty}
                          onChange={(e) => setNewDriveDifficulty(e.target.value)}
                          className="pp-input"
                        >
                          <option value="Easy">Easy</option>
                          <option value="Medium">Medium</option>
                          <option value="Hard">Hard</option>
                        </select>
                      </div>
                      <div className="sm:col-span-2">
                        <label htmlFor="cd-br" className="block text-xs font-medium mb-1">
                          Eligible Branches (comma-separated)
                        </label>
                        <input
                          id="cd-br"
                          value={newDriveBranches}
                          onChange={(e) => setNewDriveBranches(e.target.value)}
                          className="pp-input"
                        />
                      </div>
                      <div className="sm:col-span-2">
                        <label htmlFor="cd-desc" className="block text-xs font-medium mb-1">
                          Instructions / Description
                        </label>
                        <textarea
                          id="cd-desc"
                          rows={2}
                          value={newDriveDesc}
                          onChange={(e) => setNewDriveDesc(e.target.value)}
                          placeholder="Brief instructions for participating students..."
                          className="pp-input text-sm"
                        />
                      </div>
                    </div>
                    <div className="flex justify-end">
                      <button type="submit" disabled={creatingDrive} className="pp-btn-primary">
                        {creatingDrive ? "Publishing..." : "Publish College Drive"}
                      </button>
                    </div>
                  </form>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
