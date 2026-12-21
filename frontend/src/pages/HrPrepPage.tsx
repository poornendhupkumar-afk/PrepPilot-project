import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, CheckCircle2, Loader2, Save } from "lucide-react";
import { useToast } from "../context/ToastContext";
import { apiFetch, ApiError } from "../lib/api";

interface HrQuestion {
  id: string;
  question: string;
  intent: string;
  blueprint: string[];
  pitfalls: string[];
  followUps: string[];
}

interface HrCategory {
  slug: string;
  name: string;
  questions: HrQuestion[];
}

interface HrStoryRecord {
  id: string;
  questionId: string;
  situation: string;
  task: string;
  action: string;
  result: string;
  feedback?: {
    score: number;
    strengths: string[];
    improvements: string[];
    followUp?: string;
    aiGenerated?: boolean;
  } | null;
}

export function HrPrepPage() {
  const { notify } = useToast();

  const [categories, setCategories] = useState<HrCategory[]>([]);
  const [stories, setStories] = useState<Record<string, HrStoryRecord>>({});
  const [activeCategorySlug, setActiveCategorySlug] = useState("");
  const [activeQuestionId, setActiveQuestionId] = useState("");
  const [loading, setLoading] = useState(true);

  const [situation, setSituation] = useState("");
  const [task, setTask] = useState("");
  const [action, setAction] = useState("");
  const [result, setResult] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const res = await apiFetch<{
          categories: HrCategory[];
          stories: Record<string, HrStoryRecord>;
        }>("/api/v1/hr/questions");
        if (!active) return;
        setCategories(res.categories);
        setStories(res.stories || {});
        const firstCat = res.categories[0];
        if (firstCat) {
          setActiveCategorySlug(firstCat.slug);
          const firstQ = firstCat.questions[0];
          if (firstQ) {
            setActiveQuestionId(firstQ.id);
            const saved = res.stories?.[firstQ.id];
            setSituation(saved?.situation || "");
            setTask(saved?.task || "");
            setAction(saved?.action || "");
            setResult(saved?.result || "");
          }
        }
      } catch {
        if (active) notify("Could not load HR preparation bank.", "error");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [notify]);

  function selectQuestion(qId: string, storyMap = stories) {
    setActiveQuestionId(qId);
    const saved = storyMap[qId];
    setSituation(saved?.situation || "");
    setTask(saved?.task || "");
    setAction(saved?.action || "");
    setResult(saved?.result || "");
  }

  async function handleSaveAndReview(e: FormEvent) {
    e.preventDefault();
    if (!activeQuestionId) return;
    setSaving(true);
    try {
      const res = await apiFetch<{ story: HrStoryRecord }>(
        `/api/v1/hr/stories/${activeQuestionId}`,
        {
          method: "PUT",
          body: JSON.stringify({ situation, task, action, result, review: true }),
        }
      );
      setStories((prev) => ({ ...prev, [activeQuestionId]: res.story }));
      notify("STAR story saved and reviewed.", "success");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not save STAR story.", "error");
    } finally {
      setSaving(false);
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

  const activeCategory =
    categories.find((c) => c.slug === activeCategorySlug) || categories[0];
  const activeQuestion =
    activeCategory?.questions.find((q) => q.id === activeQuestionId) ||
    activeCategory?.questions[0];
  const currentStory = activeQuestion ? stories[activeQuestion.id] : undefined;

  return (
    <div className="max-w-5xl mx-auto space-y-8 pp-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 pb-6 border-b border-[var(--border-subtle)]">
        <div className="space-y-1.5">
          <h1 className="font-editorial text-3xl sm:text-4xl">HR & Behavioral Preparation</h1>
          <p className="text-sm text-[var(--text-secondary)] max-w-2xl">
            Prepare authentic STAR stories for teamwork, leadership, conflict resolution, and
            situational rounds—saved privately to your account.
          </p>
        </div>
        <Link to="/app/interviews?category=hr" className="pp-btn-secondary text-xs self-start sm:self-auto">
          Practise HR Round Aloud
          <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        {categories.map((cat) => {
          const active = activeCategory?.slug === cat.slug;
          return (
            <button
              key={cat.slug}
              type="button"
              onClick={() => {
                setActiveCategorySlug(cat.slug);
                if (cat.questions[0]) selectQuestion(cat.questions[0].id);
              }}
              className={`px-3 py-1.5 rounded-lg text-xs sm:text-sm font-medium whitespace-nowrap border transition-colors cursor-pointer ${
                active
                  ? "bg-[var(--accent-primary-soft)] border-[var(--accent-primary)] text-[var(--accent-primary-ink)]"
                  : "bg-[var(--bg-surface)] border-[var(--border-subtle)] text-[var(--text-secondary)] hover:border-[var(--border-strong)]"
              }`}
            >
              {cat.name}
            </button>
          );
        })}
      </div>

      {activeCategory && activeQuestion && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
          <div className="lg:col-span-5 space-y-6">
            {activeCategory.questions.length > 1 && (
              <div className="space-y-1.5">
                <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                  Questions in {activeCategory.name}
                </div>
                <div className="divide-y divide-[var(--border-subtle)] border-t border-b border-[var(--border-subtle)]">
                  {activeCategory.questions.map((q) => (
                    <button
                      key={q.id}
                      type="button"
                      onClick={() => selectQuestion(q.id)}
                      className={`w-full text-left py-2.5 px-2 text-xs font-medium flex items-center justify-between gap-2 cursor-pointer ${
                        q.id === activeQuestion.id
                          ? "bg-[var(--accent-primary-soft)] text-[var(--accent-primary-ink)]"
                          : "text-[var(--text-secondary)] hover:bg-[var(--bg-subtle)]"
                      }`}
                    >
                      <span className="line-clamp-2">{q.question}</span>
                      {stories[q.id] && (
                        <CheckCircle2 className="w-3.5 h-3.5 text-[var(--status-success)] shrink-0" />
                      )}
                    </button>
                  ))}
                </div>
              </div>
            )}

            <div className="space-y-4">
              <h2 className="text-lg font-semibold leading-snug">{activeQuestion.question}</h2>

              <div className="space-y-1">
                <div className="text-xs font-semibold uppercase tracking-wider text-[var(--accent-primary)]">
                  What Interviewers Evaluate
                </div>
                <p className="text-sm text-[var(--text-secondary)] leading-relaxed">
                  {activeQuestion.intent}
                </p>
              </div>

              <div className="space-y-1.5">
                <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                  Strong Answer Blueprint
                </div>
                <ul className="text-sm text-[var(--text-secondary)] space-y-1.5 pl-4 m-0 list-disc leading-relaxed">
                  {activeQuestion.blueprint.map((b) => (
                    <li key={b}>{b}</li>
                  ))}
                </ul>
              </div>

              <div className="space-y-1.5">
                <div className="text-xs font-semibold uppercase tracking-wider text-[var(--accent-amber)]">
                  Pitfalls to Avoid
                </div>
                <ul className="text-xs text-[var(--text-secondary)] space-y-1 pl-4 m-0 list-disc">
                  {activeQuestion.pitfalls.map((p) => (
                    <li key={p}>{p}</li>
                  ))}
                </ul>
              </div>
            </div>
          </div>

          <div className="lg:col-span-7 space-y-5">
            <form onSubmit={handleSaveAndReview} className="pp-surface rounded-xl p-6 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-base font-semibold">Your STAR Story Builder</h3>
                  <p className="text-xs text-[var(--text-muted)]">
                    Draft your real experience once and reuse it across campus interviews.
                  </p>
                </div>
                {currentStory?.feedback?.score && (
                  <span className="pp-badge pp-badge-accent font-mono-num">
                    Score {currentStory.feedback.score}/10
                  </span>
                )}
              </div>

              <div>
                <label htmlFor="star-s" className="block text-xs font-medium mb-1">
                  Situation — Context & project setting
                </label>
                <textarea
                  id="star-s"
                  rows={2}
                  value={situation}
                  onChange={(e) => setSituation(e.target.value)}
                  placeholder="Briefly set the scene (team size, course/hackathon/internship, constraint)..."
                  className="pp-input text-sm"
                />
              </div>

              <div>
                <label htmlFor="star-t" className="block text-xs font-medium mb-1">
                  Task — Your specific responsibility
                </label>
                <textarea
                  id="star-t"
                  rows={2}
                  value={task}
                  onChange={(e) => setTask(e.target.value)}
                  placeholder="What goal or bottleneck were you personally responsible for?"
                  className="pp-input text-sm"
                />
              </div>

              <div>
                <label htmlFor="star-a" className="block text-xs font-medium mb-1">
                  Action — Exact steps YOU took
                </label>
                <textarea
                  id="star-a"
                  rows={3}
                  value={action}
                  onChange={(e) => setAction(e.target.value)}
                  placeholder="Describe your concrete technical/team actions using 'I' instead of vague 'we'..."
                  className="pp-input text-sm"
                />
              </div>

              <div>
                <label htmlFor="star-r" className="block text-xs font-medium mb-1">
                  Result — Measurable outcome & takeaway
                </label>
                <textarea
                  id="star-r"
                  rows={2}
                  value={result}
                  onChange={(e) => setResult(e.target.value)}
                  placeholder="What improved, shipped, or changed as a result?"
                  className="pp-input text-sm"
                />
              </div>

              <div className="pt-2 flex justify-end">
                <button type="submit" disabled={saving} className="pp-btn-primary">
                  {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
                  Save & Review STAR Story
                </button>
              </div>
            </form>

            {currentStory?.feedback && (
              <div className="pp-surface rounded-xl p-5 space-y-3 pp-fade-in">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-[var(--accent-primary)]">
                    STAR Feedback
                  </span>
                  <span className="font-mono-num text-sm font-semibold text-[var(--accent-primary)]">
                    {currentStory.feedback.score} / 10
                  </span>
                </div>
                {currentStory.feedback.strengths.length > 0 && (
                  <ul className="text-xs text-[var(--text-secondary)] space-y-1 pl-4 m-0 list-disc">
                    {currentStory.feedback.strengths.map((s) => (
                      <li key={s}>{s}</li>
                    ))}
                  </ul>
                )}
                {currentStory.feedback.improvements.length > 0 && (
                  <div className="space-y-1 pt-2 border-t border-[var(--border-subtle)]">
                    <div className="text-xs font-medium text-[var(--accent-amber)]">
                      Suggestions to strengthen
                    </div>
                    <ul className="text-xs text-[var(--text-secondary)] space-y-1 pl-4 m-0 list-disc">
                      {currentStory.feedback.improvements.map((imp) => (
                        <li key={imp}>{imp}</li>
                      ))}
                    </ul>
                  </div>
                )}
                {currentStory.feedback.followUp && (
                  <p className="text-xs text-[var(--text-muted)] pt-2 border-t border-[var(--border-subtle)]">
                    <strong>Expected Follow-up:</strong> {currentStory.feedback.followUp}
                  </p>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
