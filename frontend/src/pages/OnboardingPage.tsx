import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft, ArrowRight, Check, Loader2 } from "lucide-react";
import { BrandMark } from "../components/BrandMark";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

const BRANCH_OPTIONS = [
  "Computer Science and Engineering (CSE)",
  "Information Technology (IT)",
  "Electronics and Communication (ECE)",
  "Electrical and Electronics (EEE)",
  "Mechanical Engineering",
  "Civil Engineering",
  "Artificial Intelligence & Data Science",
  "Other Engineering / Graduate",
];

const LANGUAGE_OPTIONS = ["Python", "C++", "Java", "JavaScript", "TypeScript", "C", "SQL", "Go"];

const ROLE_OPTIONS = [
  "Software Developer",
  "Backend Developer",
  "Frontend Developer",
  "Full Stack Developer",
  "Data Analyst",
  "Machine Learning Engineer",
  "Embedded Systems Engineer",
  "Mechanical Design Engineer",
  "Electronics Engineer",
  "DevOps Engineer",
];

export function OnboardingPage() {
  const { user, updateProfile } = useAuth();
  const { notify } = useToast();
  const navigate = useNavigate();

  const existing = user?.profile;
  const [step, setStep] = useState(1);
  const [saving, setSaving] = useState(false);

  const [collegeName, setCollegeName] = useState(existing?.collegeName || "");
  const [degree, setDegree] = useState(existing?.degree || "B.Tech");
  const [branch, setBranch] = useState(existing?.branch || "");
  const [academicYear, setAcademicYear] = useState(existing?.academicYear || "3rd Year");
  const [graduationYear, setGraduationYear] = useState(
    existing?.graduationYear ? String(existing.graduationYear) : "2027"
  );

  const [preferredLanguages, setPreferredLanguages] = useState<string[]>(
    existing?.preferredLanguages || ["Python"]
  );
  const [skillsInput, setSkillsInput] = useState(
    (existing?.technicalSkills || []).join(", ")
  );

  const [targetRole, setTargetRole] = useState(existing?.targetRole || "Software Developer");
  const [companiesInput, setCompaniesInput] = useState(
    (existing?.targetCompanies || []).join(", ")
  );
  const [preparationGoals, setPreparationGoals] = useState(existing?.preparationGoals || "");
  const [dailyStudyMinutes, setDailyStudyMinutes] = useState(existing?.dailyStudyMinutes || 60);

  function toggleLanguage(lang: string) {
    setPreferredLanguages((prev) =>
      prev.includes(lang) ? prev.filter((item) => item !== lang) : [...prev, lang]
    );
  }

  async function finishOnboarding(skipAll = false) {
    setSaving(true);
    try {
      const payload = skipAll
        ? { onboardingCompleted: true }
        : {
            collegeName,
            degree,
            branch,
            academicYear,
            graduationYear: graduationYear ? Number(graduationYear) : null,
            preferredLanguages,
            technicalSkills: skillsInput,
            targetRole,
            targetCompanies: companiesInput,
            preparationGoals,
            dailyStudyMinutes,
            onboardingCompleted: true,
          };
      await updateProfile(payload);
      notify("Workspace configured for your placement goals.", "success");
      navigate("/app", { replace: true });
    } catch {
      notify("Failed to save profile preferences.", "error");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="min-h-screen bg-[var(--bg-canvas)] text-[var(--text-primary)] py-10 px-4">
      <div className="max-w-2xl mx-auto">
        <div className="flex items-center justify-between mb-8">
          <div className="flex items-center gap-2.5">
            <BrandMark size={26} />
            <span className="font-semibold text-sm">PrepPilot AI</span>
          </div>
          <button
            type="button"
            disabled={saving}
            onClick={() => finishOnboarding(true)}
            className="pp-btn-ghost text-xs"
          >
            Skip for now
          </button>
        </div>

        <div className="mb-6 flex items-center gap-2">
          {[1, 2, 3].map((idx) => (
            <div key={idx} className="flex-1 flex items-center gap-2">
              <div
                className={`h-1.5 flex-1 rounded-full transition-colors ${
                  idx <= step ? "bg-[var(--accent-primary)]" : "bg-[var(--bg-muted)]"
                }`}
              />
            </div>
          ))}
        </div>

        <div className="pp-surface rounded-xl p-6 sm:p-8">
          <div className="text-xs font-mono-num text-[var(--accent-primary)] font-semibold mb-1">
            STEP {step} OF 3 • OPTIONAL FIELDS CAN BE SKIPPED
          </div>

          {step === 1 && (
            <div className="space-y-5">
              <div>
                <h1 className="text-2xl font-bold">Academic background</h1>
                <p className="text-sm text-[var(--text-secondary)] mt-1">
                  Tell us your college and branch so interview questions match your academic track.
                </p>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="sm:col-span-2">
                  <label htmlFor="ob-college" className="block text-sm font-medium mb-1.5">
                    College / University
                  </label>
                  <input
                    id="ob-college"
                    value={collegeName}
                    onChange={(e) => setCollegeName(e.target.value)}
                    placeholder="e.g., Govt. Model Engineering College, Kochi"
                    className="pp-input"
                  />
                </div>

                <div>
                  <label htmlFor="ob-degree" className="block text-sm font-medium mb-1.5">
                    Degree
                  </label>
                  <select
                    id="ob-degree"
                    value={degree}
                    onChange={(e) => setDegree(e.target.value)}
                    className="pp-input"
                  >
                    <option>B.Tech</option>
                    <option>B.E.</option>
                    <option>M.Tech</option>
                    <option>MCA</option>
                    <option>B.Sc / M.Sc</option>
                    <option>Other</option>
                  </select>
                </div>

                <div>
                  <label htmlFor="ob-branch" className="block text-sm font-medium mb-1.5">
                    Engineering branch
                  </label>
                  <select
                    id="ob-branch"
                    value={branch}
                    onChange={(e) => setBranch(e.target.value)}
                    className="pp-input"
                  >
                    <option value="">Select branch</option>
                    {BRANCH_OPTIONS.map((item) => (
                      <option key={item} value={item}>
                        {item}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label htmlFor="ob-year" className="block text-sm font-medium mb-1.5">
                    Academic year
                  </label>
                  <select
                    id="ob-year"
                    value={academicYear}
                    onChange={(e) => setAcademicYear(e.target.value)}
                    className="pp-input"
                  >
                    <option>1st Year</option>
                    <option>2nd Year</option>
                    <option>3rd Year</option>
                    <option>4th Year / Final Year</option>
                    <option>Recent Graduate / Fresher</option>
                    <option>Working Professional</option>
                  </select>
                </div>

                <div>
                  <label htmlFor="ob-grad" className="block text-sm font-medium mb-1.5">
                    Graduation year
                  </label>
                  <input
                    id="ob-grad"
                    type="number"
                    min={2015}
                    max={2035}
                    value={graduationYear}
                    onChange={(e) => setGraduationYear(e.target.value)}
                    className="pp-input"
                  />
                </div>
              </div>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-5">
              <div>
                <h1 className="text-2xl font-bold">Technical skills & languages</h1>
                <p className="text-sm text-[var(--text-secondary)] mt-1">
                  Choose the languages you code in and list core skills you want tested.
                </p>
              </div>

              <div>
                <label className="block text-sm font-medium mb-2">Preferred programming languages</label>
                <div className="flex flex-wrap gap-2">
                  {LANGUAGE_OPTIONS.map((lang) => {
                    const selected = preferredLanguages.includes(lang);
                    return (
                      <button
                        key={lang}
                        type="button"
                        onClick={() => toggleLanguage(lang)}
                        className={`px-3 py-1.5 rounded-lg text-sm font-medium border transition-colors cursor-pointer ${
                          selected
                            ? "bg-[var(--accent-primary-soft)] border-[var(--accent-primary)] text-[var(--accent-primary-ink)]"
                            : "bg-[var(--bg-surface)] border-[var(--border-strong)] text-[var(--text-secondary)] hover:bg-[var(--bg-subtle)]"
                        }`}
                      >
                        {selected && <Check className="w-3.5 h-3.5 inline mr-1" />}
                        {lang}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div>
                <label htmlFor="ob-skills" className="block text-sm font-medium mb-1.5">
                  Technical skills (comma-separated)
                </label>
                <input
                  id="ob-skills"
                  value={skillsInput}
                  onChange={(e) => setSkillsInput(e.target.value)}
                  placeholder="e.g., Data Structures, SQL, React, Flask, Operating Systems"
                  className="pp-input"
                />
              </div>
            </div>
          )}

          {step === 3 && (
            <div className="space-y-5">
              <div>
                <h1 className="text-2xl font-bold">Placement & career goals</h1>
                <p className="text-sm text-[var(--text-secondary)] mt-1">
                  Configure your target role and study cadence to personalize your dashboard.
                </p>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label htmlFor="ob-role" className="block text-sm font-medium mb-1.5">
                    Target job role
                  </label>
                  <select
                    id="ob-role"
                    value={targetRole}
                    onChange={(e) => setTargetRole(e.target.value)}
                    className="pp-input"
                  >
                    {ROLE_OPTIONS.map((role) => (
                      <option key={role} value={role}>
                        {role}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label htmlFor="ob-minutes" className="block text-sm font-medium mb-1.5">
                    Daily study target (minutes)
                  </label>
                  <select
                    id="ob-minutes"
                    value={dailyStudyMinutes}
                    onChange={(e) => setDailyStudyMinutes(Number(e.target.value))}
                    className="pp-input"
                  >
                    <option value={30}>30 minutes / day</option>
                    <option value={60}>60 minutes / day</option>
                    <option value={90}>90 minutes / day</option>
                    <option value={120}>2 hours / day</option>
                    <option value={180}>3 hours / day</option>
                  </select>
                </div>

                <div className="sm:col-span-2">
                  <label htmlFor="ob-companies" className="block text-sm font-medium mb-1.5">
                    Target companies (optional, comma-separated)
                  </label>
                  <input
                    id="ob-companies"
                    value={companiesInput}
                    onChange={(e) => setCompaniesInput(e.target.value)}
                    placeholder="e.g., TCS Digital, Zoho, Atlassian, Microsoft, Core Startups"
                    className="pp-input"
                  />
                </div>

                <div className="sm:col-span-2">
                  <label htmlFor="ob-goals" className="block text-sm font-medium mb-1.5">
                    Primary preparation goal
                  </label>
                  <textarea
                    id="ob-goals"
                    rows={3}
                    value={preparationGoals}
                    onChange={(e) => setPreparationGoals(e.target.value)}
                    placeholder="e.g., Crack campus SDE placements in 4 months and improve spoken technical explanations."
                    className="pp-input"
                  />
                </div>
              </div>
            </div>
          )}

          <div className="mt-8 pt-5 border-t border-[var(--border-subtle)] flex items-center justify-between">
            {step > 1 ? (
              <button
                type="button"
                onClick={() => setStep((s) => s - 1)}
                className="pp-btn-secondary"
              >
                <ArrowLeft className="w-4 h-4" />
                Back
              </button>
            ) : (
              <div />
            )}

            {step < 3 ? (
              <button
                type="button"
                onClick={() => setStep((s) => s + 1)}
                className="pp-btn-primary"
              >
                Continue
                <ArrowRight className="w-4 h-4" />
              </button>
            ) : (
              <button
                type="button"
                disabled={saving}
                onClick={() => finishOnboarding(false)}
                className="pp-btn-primary"
              >
                {saving ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Saving...
                  </>
                ) : (
                  <>
                    Finish & Open Dashboard
                    <ArrowRight className="w-4 h-4" />
                  </>
                )}
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
