import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  ChevronDown,
  Flag,
  Loader2,
  XCircle,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { apiFetch, ApiError } from "../lib/api";

interface SubjectSummary {
  slug: string;
  name: string;
  summary: string;
  topicCount: number;
  qaCount: number;
  mcqCount: number;
}

interface BranchEntry {
  slug: string;
  name: string;
  shortName: string;
  description: string;
  subjects: SubjectSummary[];
}

interface QaItem {
  id: string;
  difficulty: string;
  question: string;
  answer: string;
  example: string;
  commonMistake: string;
  followUps: string[];
}

interface McqItem {
  id: string;
  difficulty: string;
  question: string;
  options: string[];
}

interface TopicDetail {
  slug: string;
  name: string;
  concept: string;
  qa: QaItem[];
  mcqs: McqItem[];
}

interface SubjectDetail {
  branchSlug: string;
  branchName: string;
  slug: string;
  name: string;
  summary: string;
  topics: TopicDetail[];
}

interface QuizAttemptSummary {
  id: string;
  subjectSlug: string;
  correctCount: number;
  totalCount: number;
  scorePct: number;
  createdAt: string | null;
}

interface GradedItem {
  id: string;
  question: string;
  chosenIndex: number | null;
  correctIndex: number;
  isCorrect: boolean;
  explanation: string;
}

function guessDefaultBranch(profileBranch?: string): string {
  const b = (profileBranch || "").toLowerCase();
  if (b.includes("electronics") || b.includes("ece")) return "ece";
  if (b.includes("electrical") || b.includes("eee")) return "eee";
  if (b.includes("mechanical")) return "mech";
  if (b.includes("civil")) return "civil";
  return "cse-it";
}

export function TechnicalPrepPage() {
  const { user } = useAuth();
  const { notify } = useToast();

  const [branches, setBranches] = useState<BranchEntry[]>([]);
  const [bestScores, setBestScores] = useState<Record<string, number>>({});
  const [selectedBranch, setSelectedBranch] = useState(() =>
    guessDefaultBranch(user?.profile?.branch)
  );
  const [loadingBranches, setLoadingBranches] = useState(true);

  const [subject, setSubject] = useState<SubjectDetail | null>(null);
  const [attempts, setAttempts] = useState<QuizAttemptSummary[]>([]);
  const [loadingSubject, setLoadingSubject] = useState(false);

  const [activeTopicSlug, setActiveTopicSlug] = useState<string>("");
  const [activeTab, setActiveTab] = useState<"study" | "quiz">("study");
  const [difficultyFilter, setDifficultyFilter] = useState<string>("All");
  const [openQaId, setOpenQaId] = useState<string | null>(null);

  const [quizAnswers, setQuizAnswers] = useState<Record<string, number>>({});
  const [submittingQuiz, setSubmittingQuiz] = useState(false);
  const [quizResult, setQuizResult] = useState<{
    attempt: QuizAttemptSummary;
    graded: GradedItem[];
  } | null>(null);

  const loadBranches = useCallback(async () => {
    try {
      const res = await apiFetch<{
        branches: BranchEntry[];
        bestScores: Record<string, number>;
      }>("/api/v1/learning/branches");
      setBranches(res.branches);
      setBestScores(res.bestScores || {});
    } catch {
      notify("Could not load technical subjects.", "error");
    } finally {
      setLoadingBranches(false);
    }
  }, [notify]);

  useEffect(() => {
    loadBranches();
  }, [loadBranches]);

  async function openSubject(branchSlug: string, subjectSlug: string) {
    setLoadingSubject(true);
    setQuizResult(null);
    setQuizAnswers({});
    setActiveTab("study");
    setDifficultyFilter("All");
    try {
      const res = await apiFetch<{
        subject: SubjectDetail;
        attempts: QuizAttemptSummary[];
      }>(`/api/v1/learning/subjects/${branchSlug}/${subjectSlug}`);
      setSubject(res.subject);
      setAttempts(res.attempts || []);
      const firstTopic = res.subject.topics[0];
      setActiveTopicSlug(firstTopic?.slug || "");
      setOpenQaId(firstTopic?.qa[0]?.id || null);
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Unable to load subject.", "error");
    } finally {
      setLoadingSubject(false);
    }
  }

  async function handleSubmitQuiz() {
    if (!subject) return;
    setSubmittingQuiz(true);
    try {
      const res = await apiFetch<{
        attempt: QuizAttemptSummary;
        graded: GradedItem[];
      }>("/api/v1/learning/quiz/submit", {
        method: "POST",
        body: JSON.stringify({
          branchSlug: subject.branchSlug,
          subjectSlug: subject.slug,
          topicSlug: activeTopicSlug || null,
          answers: quizAnswers,
        }),
      });
      setQuizResult(res);
      setAttempts((prev) => [res.attempt, ...prev]);
      setBestScores((prev) => ({
        ...prev,
        [subject.slug]: Math.max(prev[subject.slug] || 0, res.attempt.scorePct),
      }));
      notify(`Quiz graded: ${res.attempt.correctCount}/${res.attempt.totalCount} (${res.attempt.scorePct}%).`, "success");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not grade quiz.", "error");
    } finally {
      setSubmittingQuiz(false);
    }
  }

  async function handleReportItem(itemId: string) {
    try {
      await apiFetch("/api/v1/learning/report", {
        method: "POST",
        body: JSON.stringify({
          contentType: "technical",
          itemId,
          reason: "Flagged by student for technical accuracy review",
        }),
      });
      notify("Flagged for accuracy review. Thank you.", "info");
    } catch {
      notify("Could not submit report.", "error");
    }
  }

  if (loadingBranches) {
    return (
      <div className="max-w-5xl mx-auto space-y-6">
        <div className="pp-skeleton h-12 w-64" />
        <div className="pp-skeleton h-64 w-full rounded-xl" />
      </div>
    );
  }

  if (loadingSubject) {
    return (
      <div className="max-w-4xl mx-auto py-16 flex justify-center">
        <Loader2 className="w-6 h-6 animate-spin text-[var(--accent-primary)]" />
      </div>
    );
  }

  if (subject) {
    const activeTopic =
      subject.topics.find((t) => t.slug === activeTopicSlug) || subject.topics[0];
    const filteredQa = (activeTopic?.qa || []).filter(
      (item) => difficultyFilter === "All" || item.difficulty === difficultyFilter
    );

    return (
      <div className="max-w-4xl mx-auto space-y-8 pp-fade-in">
        <div className="space-y-3 pb-6 border-b border-[var(--border-subtle)]">
          <button
            type="button"
            onClick={() => setSubject(null)}
            className="pp-btn-ghost px-0 text-xs text-[var(--text-muted)] hover:bg-transparent hover:text-[var(--text-primary)]"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            All subjects ({subject.branchName})
          </button>

          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
            <div>
              <h1 className="font-editorial text-3xl sm:text-4xl">{subject.name}</h1>
              <p className="text-sm text-[var(--text-secondary)] mt-1">{subject.summary}</p>
            </div>
            <Link
              to={`/app/interviews?category=technical`}
              className="pp-btn-secondary text-xs self-start sm:self-auto"
            >
              Mock Interview on {subject.name}
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        </div>

        {subject.topics.length > 1 && (
          <div className="flex flex-wrap gap-2">
            {subject.topics.map((topic) => (
              <button
                key={topic.slug}
                type="button"
                onClick={() => {
                  setActiveTopicSlug(topic.slug);
                  setOpenQaId(topic.qa[0]?.id || null);
                  setQuizAnswers({});
                  setQuizResult(null);
                }}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors cursor-pointer ${
                  activeTopic?.slug === topic.slug
                    ? "bg-[var(--accent-primary-soft)] border-[var(--accent-primary)] text-[var(--accent-primary-ink)]"
                    : "bg-[var(--bg-surface)] border-[var(--border-subtle)] text-[var(--text-secondary)] hover:border-[var(--border-strong)]"
                }`}
              >
                {topic.name}
              </button>
            ))}
          </div>
        )}

        {activeTopic && (
          <div className="space-y-6">
            <div className="pp-surface rounded-xl p-5 space-y-1.5">
              <div className="text-xs font-semibold uppercase tracking-wider text-[var(--accent-primary)]">
                Core Concept — {activeTopic.name}
              </div>
              <p className="text-sm text-[var(--text-secondary)] leading-relaxed">
                {activeTopic.concept}
              </p>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border-subtle)]">
              <div className="flex items-center gap-6">
                <button
                  type="button"
                  onClick={() => setActiveTab("study")}
                  className={`pb-3 text-sm font-medium border-b-2 cursor-pointer transition-colors ${
                    activeTab === "study"
                      ? "border-[var(--accent-primary)] text-[var(--text-primary)]"
                      : "border-transparent text-[var(--text-muted)] hover:text-[var(--text-primary)]"
                  }`}
                >
                  Interview Q&A ({activeTopic.qa.length})
                </button>
                <button
                  type="button"
                  onClick={() => setActiveTab("quiz")}
                  className={`pb-3 text-sm font-medium border-b-2 cursor-pointer transition-colors ${
                    activeTab === "quiz"
                      ? "border-[var(--accent-primary)] text-[var(--text-primary)]"
                      : "border-transparent text-[var(--text-muted)] hover:text-[var(--text-primary)]"
                  }`}
                >
                  Topic Quiz ({activeTopic.mcqs.length})
                </button>
              </div>

              {activeTab === "study" && (
                <div className="flex items-center gap-1.5 pb-2">
                  {["All", "Beginner", "Intermediate", "Advanced"].map((lvl) => (
                    <button
                      key={lvl}
                      type="button"
                      onClick={() => setDifficultyFilter(lvl)}
                      className={`px-2.5 py-1 rounded text-xs cursor-pointer ${
                        difficultyFilter === lvl
                          ? "bg-[var(--bg-subtle)] text-[var(--text-primary)] font-medium"
                          : "text-[var(--text-muted)] hover:text-[var(--text-primary)]"
                      }`}
                    >
                      {lvl}
                    </button>
                  ))}
                </div>
              )}
            </div>

            {activeTab === "study" && (
              <div className="divide-y divide-[var(--border-subtle)] border-b border-[var(--border-subtle)]">
                {filteredQa.length === 0 ? (
                  <p className="py-6 text-sm text-[var(--text-muted)]">
                    No questions at {difficultyFilter} level in this topic yet. Select &ldquo;All&rdquo;
                    to view available questions.
                  </p>
                ) : (
                  filteredQa.map((item) => {
                    const isOpen = openQaId === item.id;
                    return (
                      <div key={item.id} className="py-5 space-y-3">
                        <button
                          type="button"
                          onClick={() => setOpenQaId(isOpen ? null : item.id)}
                          aria-expanded={isOpen}
                          className="w-full flex items-start justify-between gap-4 text-left cursor-pointer"
                        >
                          <div className="space-y-1">
                            <span className="pp-badge text-[11px]">{item.difficulty}</span>
                            <div className="text-base font-medium leading-snug">{item.question}</div>
                          </div>
                          <ChevronDown
                            className={`w-4 h-4 shrink-0 mt-1 text-[var(--text-muted)] transition-transform ${
                              isOpen ? "rotate-180" : ""
                            }`}
                          />
                        </button>

                        {isOpen && (
                          <div className="pt-2 space-y-4 text-sm pp-fade-in">
                            <div className="space-y-1">
                              <div className="text-xs font-semibold uppercase tracking-wider text-[var(--accent-primary)]">
                                Interview-Ready Answer
                              </div>
                              <p className="text-[var(--text-primary)] leading-relaxed">
                                {item.answer}
                              </p>
                            </div>

                            <div className="pl-3.5 border-l-2 border-[var(--accent-primary-border)] space-y-1">
                              <div className="text-xs font-medium text-[var(--text-muted)]">
                                Practical Example
                              </div>
                              <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
                                {item.example}
                              </p>
                            </div>

                            <div className="text-xs text-[var(--text-secondary)]">
                              <strong className="text-[var(--accent-amber)]">Common Mistake: </strong>
                              {item.commonMistake}
                            </div>

                            {item.followUps.length > 0 && (
                              <div className="space-y-1">
                                <div className="text-xs font-medium text-[var(--text-muted)]">
                                  Likely Follow-ups
                                </div>
                                <ul className="text-xs text-[var(--text-secondary)] space-y-1 pl-4 m-0 list-disc">
                                  {item.followUps.map((f) => (
                                    <li key={f}>{f}</li>
                                  ))}
                                </ul>
                              </div>
                            )}

                            <div className="flex justify-end">
                              <button
                                type="button"
                                onClick={() => handleReportItem(item.id)}
                                className="pp-btn-ghost text-xs py-1 px-2 text-[var(--text-muted)]"
                              >
                                <Flag className="w-3 h-3" />
                                Report inaccuracy
                              </button>
                            </div>
                          </div>
                        )}
                      </div>
                    );
                  })
                )}
              </div>
            )}

            {activeTab === "quiz" && (
              <div className="space-y-6">
                {quizResult && (
                  <div className="pp-surface rounded-xl p-5 flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <div className="text-xs text-[var(--text-muted)]">Quiz Result</div>
                      <div className="text-xl font-semibold font-mono-num text-[var(--accent-primary)]">
                        {quizResult.attempt.correctCount} / {quizResult.attempt.totalCount} (
                        {quizResult.attempt.scorePct}%)
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={() => {
                        setQuizAnswers({});
                        setQuizResult(null);
                      }}
                      className="pp-btn-secondary text-xs"
                    >
                      Retake Quiz
                    </button>
                  </div>
                )}

                <div className="space-y-5">
                  {activeTopic.mcqs.map((mcq, idx) => {
                    const gradedItem = quizResult?.graded.find((g) => g.id === mcq.id);
                    return (
                      <div key={mcq.id} className="pp-surface rounded-xl p-5 space-y-3">
                        <div className="flex items-start justify-between gap-3">
                          <div className="text-sm font-medium leading-relaxed">
                            {idx + 1}. {mcq.question}
                          </div>
                          <span className="pp-badge text-[11px] shrink-0">{mcq.difficulty}</span>
                        </div>

                        <div className="space-y-2">
                          {mcq.options.map((opt, optIdx) => {
                            const selected = quizAnswers[mcq.id] === optIdx;
                            const isCorrectOpt = gradedItem?.correctIndex === optIdx;
                            const isWrongChosen =
                              gradedItem && selected && !gradedItem.isCorrect;

                            return (
                              <button
                                key={opt}
                                type="button"
                                disabled={Boolean(quizResult)}
                                onClick={() =>
                                  setQuizAnswers((prev) => ({ ...prev, [mcq.id]: optIdx }))
                                }
                                className={`w-full text-left px-3.5 py-2.5 rounded-lg border text-sm flex items-center justify-between gap-2 transition-colors cursor-pointer ${
                                  isCorrectOpt
                                    ? "bg-[var(--status-success-soft)] border-[var(--status-success)] text-[var(--text-primary)]"
                                    : isWrongChosen
                                      ? "bg-[var(--status-danger-soft)] border-[var(--status-danger)] text-[var(--text-primary)]"
                                      : selected
                                        ? "bg-[var(--accent-primary-soft)] border-[var(--accent-primary)] text-[var(--text-primary)]"
                                        : "bg-[var(--bg-canvas)] border-[var(--border-subtle)] hover:border-[var(--border-strong)] text-[var(--text-secondary)]"
                                }`}
                              >
                                <span>{opt}</span>
                                {isCorrectOpt && (
                                  <CheckCircle2 className="w-4 h-4 text-[var(--status-success)] shrink-0" />
                                )}
                                {isWrongChosen && (
                                  <XCircle className="w-4 h-4 text-[var(--status-danger)] shrink-0" />
                                )}
                              </button>
                            );
                          })}
                        </div>

                        {gradedItem && (
                          <p className="text-xs text-[var(--text-secondary)] pt-2 border-t border-[var(--border-subtle)] leading-relaxed">
                            <strong>Explanation:</strong> {gradedItem.explanation}
                          </p>
                        )}
                      </div>
                    );
                  })}
                </div>

                {!quizResult && (
                  <div className="flex justify-end">
                    <button
                      type="button"
                      disabled={submittingQuiz || Object.keys(quizAnswers).length === 0}
                      onClick={handleSubmitQuiz}
                      className="pp-btn-primary"
                    >
                      {submittingQuiz ? (
                        <>
                          <Loader2 className="w-4 h-4 animate-spin" />
                          Grading...
                        </>
                      ) : (
                        "Submit Quiz"
                      )}
                    </button>
                  </div>
                )}

                {attempts.length > 0 && (
                  <div className="pt-4 border-t border-[var(--border-subtle)] space-y-2">
                    <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                      Your Recent Quiz Attempts
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {attempts.slice(0, 5).map((att) => (
                        <span key={att.id} className="pp-badge font-mono-num">
                          {att.correctCount}/{att.totalCount} ({att.scorePct}%)
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>
    );
  }

  const currentBranch = branches.find((b) => b.slug === selectedBranch) || branches[0];

  return (
    <div className="max-w-5xl mx-auto space-y-8 pp-fade-in">
      <div className="space-y-1.5 pb-6 border-b border-[var(--border-subtle)]">
        <h1 className="font-editorial text-3xl sm:text-4xl">Technical Preparation</h1>
        <p className="text-sm text-[var(--text-secondary)] max-w-2xl">
          Verified placement concepts, interview-ready answers, common mistakes, and topic quizzes
          organized by engineering branch.
        </p>
      </div>

      <div className="flex items-center gap-2 overflow-x-auto pp-no-scrollbar pb-1">
        {branches.map((branch) => {
          const active = currentBranch?.slug === branch.slug;
          return (
            <button
              key={branch.slug}
              type="button"
              onClick={() => setSelectedBranch(branch.slug)}
              className={`px-3.5 py-2 rounded-lg text-sm font-medium whitespace-nowrap border transition-colors cursor-pointer ${
                active
                  ? "bg-[var(--accent-primary-soft)] border-[var(--accent-primary)] text-[var(--accent-primary-ink)]"
                  : "bg-[var(--bg-surface)] border-[var(--border-subtle)] text-[var(--text-secondary)] hover:border-[var(--border-strong)]"
              }`}
            >
              {branch.shortName}
            </button>
          );
        })}
      </div>

      {currentBranch && (
        <div className="space-y-4">
          <p className="text-sm text-[var(--text-secondary)]">{currentBranch.description}</p>

          <div className="divide-y divide-[var(--border-subtle)] border-t border-b border-[var(--border-subtle)]">
            {currentBranch.subjects.map((subj) => {
              const best = bestScores[subj.slug];
              return (
                <button
                  key={subj.slug}
                  type="button"
                  onClick={() => openSubject(currentBranch.slug, subj.slug)}
                  className="w-full text-left py-5 px-3 -mx-3 rounded-lg hover:bg-[var(--bg-subtle)]/60 flex flex-col sm:flex-row sm:items-center justify-between gap-3 transition-colors cursor-pointer"
                >
                  <div className="space-y-1 min-w-0">
                    <div className="text-base font-medium text-[var(--text-primary)]">
                      {subj.name}
                    </div>
                    <p className="text-xs sm:text-sm text-[var(--text-secondary)]">
                      {subj.summary}
                    </p>
                  </div>

                  <div className="flex items-center gap-4 shrink-0 text-xs text-[var(--text-muted)]">
                    <span className="font-mono-num">
                      {subj.qaCount} Q&A • {subj.mcqCount} MCQs
                    </span>
                    {best !== undefined && (
                      <span className="pp-badge pp-badge-accent font-mono-num">
                        Best {best}%
                      </span>
                    )}
                    <ArrowRight className="w-4 h-4 text-[var(--text-muted)]" />
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
