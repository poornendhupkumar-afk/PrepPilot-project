import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { Loader2, Save, ShieldAlert, Trash2 } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { useToast } from "../context/ToastContext";
import { ApiError } from "../lib/api";

export function SettingsPage() {
  const { user, updateProfile, deleteAccount } = useAuth();
  const { theme, setTheme } = useTheme();
  const { notify } = useToast();
  const navigate = useNavigate();

  const p = user?.profile;
  const [fullName, setFullName] = useState(user?.fullName || "");
  const [collegeName, setCollegeName] = useState(p?.collegeName || "");
  const [degree, setDegree] = useState(p?.degree || "B.Tech");
  const [branch, setBranch] = useState(p?.branch || "");
  const [academicYear, setAcademicYear] = useState(p?.academicYear || "");
  const [graduationYear, setGraduationYear] = useState(
    p?.graduationYear ? String(p.graduationYear) : ""
  );
  const [targetRole, setTargetRole] = useState(p?.targetRole || "");
  const [technicalSkills, setTechnicalSkills] = useState((p?.technicalSkills || []).join(", "));
  const [preferredLanguages, setPreferredLanguages] = useState(
    (p?.preferredLanguages || []).join(", ")
  );
  const [targetCompanies, setTargetCompanies] = useState((p?.targetCompanies || []).join(", "));
  const [preparationGoals, setPreparationGoals] = useState(p?.preparationGoals || "");
  const [dailyStudyMinutes, setDailyStudyMinutes] = useState(p?.dailyStudyMinutes || 60);
  const [allowVideoAnalysis, setAllowVideoAnalysis] = useState(p?.allowVideoAnalysis ?? true);
  const [allowRecordingStorage, setAllowRecordingStorage] = useState(
    p?.allowRecordingStorage ?? false
  );

  const [saving, setSaving] = useState(false);
  const [deletePassword, setDeletePassword] = useState("");
  const [deleting, setDeleting] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);

  async function handleSave(e: FormEvent) {
    e.preventDefault();
    setSaving(true);
    try {
      await updateProfile({
        fullName,
        collegeName,
        degree,
        branch,
        academicYear,
        graduationYear: graduationYear ? Number(graduationYear) : null,
        targetRole,
        technicalSkills,
        preferredLanguages,
        targetCompanies,
        preparationGoals,
        dailyStudyMinutes,
        allowVideoAnalysis,
        allowRecordingStorage,
        onboardingCompleted: true,
      });
      notify("Profile and privacy settings saved.", "success");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not save profile.", "error");
    } finally {
      setSaving(false);
    }
  }

  async function handleDeleteAccount(e: FormEvent) {
    e.preventDefault();
    setDeleting(true);
    try {
      await deleteAccount(deletePassword);
      notify("Your account has been permanently deleted.", "info");
      navigate("/", { replace: true });
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Password confirmation failed.", "error");
    } finally {
      setDeleting(false);
    }
  }

  return (
    <div className="max-w-2xl mx-auto space-y-8 pp-fade-in">
      <div className="space-y-1 pb-5 border-b border-[var(--border-subtle)]">
        <h1 className="font-editorial text-3xl sm:text-4xl">Profile & Settings</h1>
        <p className="text-sm text-[var(--text-secondary)]">
          Manage your academic profile, placement targets, media privacy, and appearance.
        </p>
      </div>

      <form onSubmit={handleSave} className="pp-surface rounded-xl p-6 sm:p-8 space-y-6">
        <div>
          <h2 className="text-lg font-bold">Student & Placement Profile</h2>
          <p className="text-xs text-[var(--text-secondary)] mt-1">
            Used to tailor interview defaults, preparation tasks, and future placement roadmaps.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label htmlFor="set-name" className="block text-sm font-medium mb-1.5">
              Full name
            </label>
            <input
              id="set-name"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="pp-input"
            />
          </div>

          <div>
            <label htmlFor="set-email" className="block text-sm font-medium mb-1.5">
              Account email
            </label>
            <input
              id="set-email"
              value={user?.email || ""}
              disabled
              className="pp-input opacity-70 cursor-not-allowed"
            />
          </div>

          <div className="sm:col-span-2">
            <label htmlFor="set-college" className="block text-sm font-medium mb-1.5">
              College / University
            </label>
            <input
              id="set-college"
              value={collegeName}
              onChange={(e) => setCollegeName(e.target.value)}
              placeholder="Your engineering college or university"
              className="pp-input"
            />
          </div>

          <div>
            <label htmlFor="set-degree" className="block text-sm font-medium mb-1.5">
              Degree
            </label>
            <input
              id="set-degree"
              value={degree}
              onChange={(e) => setDegree(e.target.value)}
              className="pp-input"
            />
          </div>

          <div>
            <label htmlFor="set-branch" className="block text-sm font-medium mb-1.5">
              Engineering branch
            </label>
            <input
              id="set-branch"
              value={branch}
              onChange={(e) => setBranch(e.target.value)}
              placeholder="e.g., CSE, ECE, Mechanical"
              className="pp-input"
            />
          </div>

          <div>
            <label htmlFor="set-year" className="block text-sm font-medium mb-1.5">
              Academic year
            </label>
            <input
              id="set-year"
              value={academicYear}
              onChange={(e) => setAcademicYear(e.target.value)}
              placeholder="e.g., 3rd Year"
              className="pp-input"
            />
          </div>

          <div>
            <label htmlFor="set-grad" className="block text-sm font-medium mb-1.5">
              Graduation year
            </label>
            <input
              id="set-grad"
              type="number"
              min={2015}
              max={2035}
              value={graduationYear}
              onChange={(e) => setGraduationYear(e.target.value)}
              className="pp-input"
            />
          </div>

          <div>
            <label htmlFor="set-role" className="block text-sm font-medium mb-1.5">
              Target job role
            </label>
            <input
              id="set-role"
              value={targetRole}
              onChange={(e) => setTargetRole(e.target.value)}
              placeholder="e.g., Software Developer"
              className="pp-input"
            />
          </div>

          <div>
            <label htmlFor="set-study" className="block text-sm font-medium mb-1.5">
              Daily study target (minutes)
            </label>
            <input
              id="set-study"
              type="number"
              min={15}
              max={600}
              value={dailyStudyMinutes}
              onChange={(e) => setDailyStudyMinutes(Number(e.target.value))}
              className="pp-input"
            />
          </div>

          <div className="sm:col-span-2">
            <label htmlFor="set-langs" className="block text-sm font-medium mb-1.5">
              Preferred programming languages (comma-separated)
            </label>
            <input
              id="set-langs"
              value={preferredLanguages}
              onChange={(e) => setPreferredLanguages(e.target.value)}
              placeholder="Python, C++, JavaScript"
              className="pp-input"
            />
          </div>

          <div className="sm:col-span-2">
            <label htmlFor="set-skills" className="block text-sm font-medium mb-1.5">
              Technical skills (comma-separated)
            </label>
            <input
              id="set-skills"
              value={technicalSkills}
              onChange={(e) => setTechnicalSkills(e.target.value)}
              placeholder="DSA, DBMS, OS, React, Flask"
              className="pp-input"
            />
          </div>

          <div className="sm:col-span-2">
            <label htmlFor="set-companies" className="block text-sm font-medium mb-1.5">
              Target companies (comma-separated)
            </label>
            <input
              id="set-companies"
              value={targetCompanies}
              onChange={(e) => setTargetCompanies(e.target.value)}
              placeholder="Zoho, TCS Digital, Product Startups"
              className="pp-input"
            />
          </div>

          <div className="sm:col-span-2">
            <label htmlFor="set-goals" className="block text-sm font-medium mb-1.5">
              Preparation goals
            </label>
            <textarea
              id="set-goals"
              rows={3}
              value={preparationGoals}
              onChange={(e) => setPreparationGoals(e.target.value)}
              className="pp-input"
            />
          </div>
        </div>

        <div className="pt-4 border-t border-[var(--border-subtle)] space-y-3">
          <h3 className="text-sm font-semibold">Privacy & Media Consent</h3>
          <label className="flex items-start gap-3 text-sm cursor-pointer">
            <input
              type="checkbox"
              checked={allowVideoAnalysis}
              onChange={(e) => setAllowVideoAnalysis(e.target.checked)}
              className="mt-1"
            />
            <span>
              <span className="font-medium block">Enable client-side video framing cues</span>
              <span className="text-xs text-[var(--text-secondary)]">
                Measures face visibility, centered framing, and camera-facing alignment locally in
                your browser. Does not claim to detect emotions or personality.
              </span>
            </span>
          </label>

          <label className="flex items-start gap-3 text-sm cursor-pointer">
            <input
              type="checkbox"
              checked={allowRecordingStorage}
              onChange={(e) => setAllowRecordingStorage(e.target.checked)}
              className="mt-1"
            />
            <span>
              <span className="font-medium block">Consent to optional recording replay storage</span>
              <span className="text-xs text-[var(--text-secondary)]">
                Off by default. Audio/video clips are processed only for transcription and discarded
                immediately unless you explicitly opt in for future replay storage.
              </span>
            </span>
          </label>
        </div>

        <div className="pt-4 border-t border-[var(--border-subtle)] flex items-center justify-between">
          <div className="flex items-center gap-2 text-xs text-[var(--text-secondary)]">
            <span>Theme:</span>
            <button
              type="button"
              onClick={() => setTheme("light")}
              className={`px-2.5 py-1 rounded border cursor-pointer ${
                theme === "light"
                  ? "border-[var(--accent-primary)] bg-[var(--accent-primary-soft)] text-[var(--accent-primary-ink)]"
                  : "border-[var(--border-strong)]"
              }`}
            >
              Light
            </button>
            <button
              type="button"
              onClick={() => setTheme("dark")}
              className={`px-2.5 py-1 rounded border cursor-pointer ${
                theme === "dark"
                  ? "border-[var(--accent-primary)] bg-[var(--accent-primary-soft)] text-[var(--accent-primary-ink)]"
                  : "border-[var(--border-strong)]"
              }`}
            >
              Dark
            </button>
          </div>

          <button type="submit" disabled={saving} className="pp-btn-primary">
            {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
            Save Changes
          </button>
        </div>
      </form>

      <section className="pp-surface rounded-xl p-6 border-[var(--status-danger)]/35 space-y-4">
        <div className="flex items-start gap-3">
          <ShieldAlert className="w-5 h-5 text-[var(--status-danger)] shrink-0 mt-0.5" />
          <div>
            <h3 className="text-base font-bold text-[var(--status-danger)]">Delete Account</h3>
            <p className="text-xs text-[var(--text-secondary)] mt-1">
              Permanently remove your PrepPilot account, student profile, and all private interview
              history. This action cannot be undone.
            </p>
          </div>
        </div>

        {!deleteOpen ? (
          <button
            type="button"
            onClick={() => setDeleteOpen(true)}
            className="pp-btn-danger text-xs"
          >
            <Trash2 className="w-3.5 h-3.5" />
            Request Account Deletion
          </button>
        ) : (
          <form onSubmit={handleDeleteAccount} className="space-y-3 max-w-sm">
            <label htmlFor="del-pw" className="block text-xs font-medium">
              Enter your password to confirm permanent deletion
            </label>
            <input
              id="del-pw"
              type="password"
              required
              value={deletePassword}
              onChange={(e) => setDeletePassword(e.target.value)}
              placeholder="Current password"
              className="pp-input"
            />
            <div className="flex items-center gap-2">
              <button type="submit" disabled={deleting} className="pp-btn-danger text-xs">
                {deleting ? "Deleting..." : "Confirm Permanent Delete"}
              </button>
              <button
                type="button"
                onClick={() => {
                  setDeleteOpen(false);
                  setDeletePassword("");
                }}
                className="pp-btn-ghost text-xs"
              >
                Cancel
              </button>
            </div>
          </form>
        )}
      </section>
    </div>
  );
}
