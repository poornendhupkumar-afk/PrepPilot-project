import { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, ChevronDown, Menu, Moon, Sun, X } from "lucide-react";
import { BrandMark } from "../components/BrandMark";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";

type PreviewMode = "interview" | "defence" | "coding";

const FAQ_ITEMS = [
  {
    q: "Who is PrepPilot designed for?",
    a: "PrepPilot is built for B.Tech and engineering students, graduates, and freshers preparing for internships, campus placements, and off-campus interviews across CSE, IT, ECE, EEE, Mechanical, and Civil streams.",
  },
  {
    q: "Does PrepPilot detect emotions or confidence from facial expressions?",
    a: "No. We never claim to infer emotions, honesty, or confidence from your face. When video framing is turned on, PrepPilot measures only observable cues—face visibility, centered framing, looking away, speaking pace, and filler words.",
  },
  {
    q: "Can I practise without turning on my camera?",
    a: "Yes. Every mock interview supports Text, Audio, and Video modes. Camera and microphone access is requested only when you begin a recording, and framing cues can be disabled anytime.",
  },
  {
    q: "Are my interview transcripts and reports private?",
    a: "Yes. Every student gets an isolated account. Your interview history, scores, and exported reports are scoped strictly to your account and are never visible to other students.",
  },
  {
    q: "How are scores calculated?",
    a: "Each answer is scored from 0 to 10 across relevance, technical depth, structure, and delivery clarity. Scores measure preparation progress over time and are never presented as hiring guarantees.",
  },
];

const FEATURE_ROWS = [
  {
    category: "Mock Interviews",
    title: "Text, voice, and camera rounds with transparent scoring",
    description:
      "Practise technical, HR, behavioral, and stress-test rounds tailored to your role and branch. Spoken responses are transcribed with Whisper and reviewed with pace, filler count, and rubric scores.",
    status: "Live",
  },
  {
    category: "Coding Lab",
    title: "In-browser DSA editor with isolated test validation",
    description:
      "Write solutions in Python, C, C++, Java, or JavaScript against sample and hidden test cases, paired with an AI coach that discusses edge cases and complexity without spoiling the answer.",
    status: "Live",
  },
  {
    category: "Project Defence",
    title: "Defend the actual projects listed on your resume",
    description:
      "Face realistic panel follow-ups on architecture decisions, database trade-offs, failure handling, and your personal implementation contribution.",
    status: "Live",
  },
  {
    category: "Resume & Learning",
    title: "Core engineering subjects and resume gap checks",
    description:
      "Revise placement fundamentals across CS and core engineering branches, compare your PDF resume against job descriptions, and track weak categories automatically.",
    status: "Live",
  },
];

const SUBJECT_STREAMS = [
  {
    group: "Computer Science & IT",
    topics: ["Data Structures & Algorithms", "DBMS & SQL", "Operating Systems", "Computer Networks", "OOP & Design"],
  },
  {
    group: "Core Engineering Branches",
    topics: ["Electronics & Communication", "Electrical & Electronics", "Mechanical Engineering", "Civil Engineering"],
  },
  {
    group: "Placement Rounds",
    topics: ["Technical Interviews", "HR & Behavioral (STAR)", "Project Defence", "Interview Stress Test"],
  },
];

export function LandingPage() {
  const { user } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [preview, setPreview] = useState<PreviewMode>("interview");
  const [openFaq, setOpenFaq] = useState<number | null>(0);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  return (
    <div className="min-h-screen bg-[var(--bg-canvas)] text-[var(--text-primary)]">
      <header className="sticky top-0 z-40 h-16 bg-[var(--bg-canvas)]/92 backdrop-blur-md border-b border-[var(--border-subtle)]">
        <div className="max-w-6xl mx-auto h-full px-4 sm:px-6 grid grid-cols-[1fr_auto] lg:grid-cols-[1fr_auto_1fr] items-center gap-4">
          <div className="justify-self-start flex items-center">
            <Link to="/" className="flex items-center gap-2.5 whitespace-nowrap shrink-0">
              <BrandMark size={26} />
              <span className="font-semibold text-[15px] tracking-tight">PrepPilot</span>
            </Link>
          </div>

          <nav
            aria-label="Landing navigation"
            className="hidden lg:flex items-center justify-center gap-8"
          >
            <a
              href="#how-it-works"
              className="text-sm font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)] whitespace-nowrap transition-colors"
            >
              How It Works
            </a>
            <a
              href="#features"
              className="text-sm font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)] whitespace-nowrap transition-colors"
            >
              Features
            </a>
            <a
              href="#students"
              className="text-sm font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)] whitespace-nowrap transition-colors"
            >
              For Students
            </a>
            <a
              href="#faq"
              className="text-sm font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)] whitespace-nowrap transition-colors"
            >
              FAQ
            </a>
          </nav>

          <div className="justify-self-end flex items-center gap-2.5">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label="Toggle color theme"
              className="pp-btn-ghost p-2"
            >
              {theme === "dark" ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>

            {user ? (
              <Link to="/app" className="pp-btn-primary">
                Dashboard
                <ArrowRight className="w-4 h-4" />
              </Link>
            ) : (
              <>
                <Link to="/login" className="pp-btn-ghost hidden sm:inline-flex">
                  Log in
                </Link>
                <Link to="/register" className="pp-btn-primary text-xs sm:text-sm px-3 py-2 sm:px-4">
                  Start Practising
                </Link>
              </>
            )}

            <button
              type="button"
              onClick={() => setMobileMenuOpen((open) => !open)}
              aria-label={mobileMenuOpen ? "Close menu" : "Open menu"}
              className="lg:hidden pp-btn-ghost p-2"
            >
              {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          </div>
        </div>

        {mobileMenuOpen && (
          <div className="lg:hidden border-b border-[var(--border-subtle)] bg-[var(--bg-surface)] px-4 py-4 space-y-2 shadow-sm">
            {[
              ["#how-it-works", "How It Works"],
              ["#features", "Features"],
              ["#students", "For Students"],
              ["#faq", "FAQ"],
            ].map(([href, label]) => (
              <a
                key={href}
                href={href}
                onClick={() => setMobileMenuOpen(false)}
                className="block px-3 py-2 rounded-md text-sm font-medium text-[var(--text-secondary)] hover:bg-[var(--bg-subtle)] hover:text-[var(--text-primary)]"
              >
                {label}
              </a>
            ))}
            {!user && (
              <Link
                to="/login"
                onClick={() => setMobileMenuOpen(false)}
                className="block px-3 py-2 rounded-md text-sm font-medium text-[var(--text-secondary)] hover:bg-[var(--bg-subtle)] hover:text-[var(--text-primary)] sm:hidden"
              >
                Log in
              </Link>
            )}
          </div>
        )}
      </header>

      <main>
        <section className="pt-20 pb-20 sm:pt-28 sm:pb-24 px-4 sm:px-6">
          <div className="max-w-4xl mx-auto">
            <h1 className="font-editorial text-5xl sm:text-6xl lg:text-[4.25rem] leading-[1.06] text-[var(--text-primary)] max-w-3xl">
              Interview preparation, stripped of the guesswork.
            </h1>
            <p className="mt-6 text-base sm:text-lg text-[var(--text-secondary)] leading-relaxed max-w-xl">
              PrepPilot is a calm, structured workspace where engineering students practise
              technical, HR, and project interviews—and leave every session knowing exactly what to
              improve next.
            </p>

            <div className="mt-9 flex flex-wrap items-center gap-3">
              <Link to={user ? "/app" : "/register"} className="pp-btn-primary px-5 py-3 text-sm">
                Start Practising
                <ArrowRight className="w-4 h-4" />
              </Link>
              <a href="#features" className="pp-btn-secondary px-5 py-3 text-sm">
                Explore Features
              </a>
            </div>
          </div>
        </section>

        <section className="pb-20 sm:pb-28 px-4 sm:px-6 border-b border-[var(--border-subtle)]">
          <div className="max-w-5xl mx-auto">
            <div className="flex items-center justify-between flex-wrap gap-3 mb-4">
              <span className="text-xs font-medium uppercase tracking-wider text-[var(--text-muted)]">
                Inside the Workspace
              </span>
              <div className="flex items-center gap-5">
                {(
                  [
                    ["interview", "Interview Room"],
                    ["defence", "Project Defence"],
                    ["coding", "Coding Lab"],
                  ] as const
                ).map(([key, label]) => (
                  <button
                    key={key}
                    type="button"
                    onClick={() => setPreview(key)}
                    className={`text-xs sm:text-sm font-medium pb-1 border-b-2 transition-colors whitespace-nowrap cursor-pointer ${
                      preview === key
                        ? "border-[var(--accent-primary)] text-[var(--text-primary)]"
                        : "border-transparent text-[var(--text-muted)] hover:text-[var(--text-primary)]"
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </div>

            <div className="pp-surface rounded-xl overflow-hidden">
              {preview === "interview" && (
                <div className="grid grid-cols-1 md:grid-cols-12 divide-y md:divide-y-0 md:divide-x divide-[var(--border-subtle)]">
                  <div className="md:col-span-7 p-6 sm:p-8 space-y-5">
                    <div className="flex items-center justify-between text-xs text-[var(--text-muted)]">
                      <span>Backend Developer • Question 2 of 3</span>
                      <span className="font-mono-num">01:38</span>
                    </div>
                    <p className="text-base sm:text-lg font-medium leading-relaxed text-[var(--text-primary)]">
                      &ldquo;When does adding a database index improve query latency, and when does
                      it start hurting write throughput?&rdquo;
                    </p>
                    <div className="pt-4 border-t border-[var(--border-subtle)] space-y-1.5">
                      <div className="text-xs text-[var(--text-muted)]">
                        Spoken transcript • 132 WPM • 1 filler word
                      </div>
                      <p className="text-sm text-[var(--text-secondary)] leading-relaxed">
                        &ldquo;B-tree indexes let PostgreSQL narrow lookups logarithmically instead
                        of scanning the full table, but every insert or update also has to maintain
                        those index pages...&rdquo;
                      </p>
                    </div>
                  </div>
                  <div className="md:col-span-5 p-6 sm:p-8 bg-[var(--bg-subtle)]/55 space-y-4">
                    <div className="flex items-baseline justify-between">
                      <span className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                        Rubric Score
                      </span>
                      <span className="font-mono-num text-2xl font-semibold text-[var(--accent-primary)]">
                        8.2 / 10
                      </span>
                    </div>
                    <div className="space-y-2.5 pt-1">
                      {[
                        ["Relevance & Accuracy", "8.5"],
                        ["Technical Depth", "8.0"],
                        ["Structure & Clarity", "8.5"],
                        ["Delivery Pace", "7.8"],
                      ].map(([label, score]) => (
                        <div
                          key={label}
                          className="flex items-center justify-between text-xs border-b border-[var(--border-subtle)] pb-2 last:border-0"
                        >
                          <span className="text-[var(--text-secondary)]">{label}</span>
                          <span className="font-mono-num font-medium">{score} / 10</span>
                        </div>
                      ))}
                    </div>
                    <p className="text-xs text-[var(--text-secondary)] leading-relaxed pt-1">
                      Suggestion: mention composite index column ordering and high-churn columns.
                    </p>
                  </div>
                </div>
              )}

              {preview === "defence" && (
                <div className="grid grid-cols-1 md:grid-cols-12 divide-y md:divide-y-0 md:divide-x divide-[var(--border-subtle)]">
                  <div className="md:col-span-7 p-6 sm:p-8 space-y-4">
                    <div className="text-xs text-[var(--text-muted)]">
                      Defending: Campus Placement Portal (Flask + PostgreSQL)
                    </div>
                    <p className="text-base sm:text-lg font-medium leading-relaxed">
                      &ldquo;You run file uploads and AI evaluations synchronously in Flask. What
                      breaks when 200 students submit during a mock drive, and what part did you
                      implement personally?&rdquo;
                    </p>
                  </div>
                  <div className="md:col-span-5 p-6 sm:p-8 bg-[var(--bg-subtle)]/55 space-y-3">
                    <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                      Panel Focus
                    </div>
                    <ul className="text-sm text-[var(--text-secondary)] space-y-2 pl-4 m-0 list-disc">
                      <li>Architecture trade-off justification</li>
                      <li>Failure handling & timeout strategy</li>
                      <li>Clear individual contribution</li>
                    </ul>
                  </div>
                </div>
              )}

              {preview === "coding" && (
                <div className="grid grid-cols-1 md:grid-cols-12 divide-y md:divide-y-0 md:divide-x divide-[var(--border-subtle)]">
                  <div className="md:col-span-5 p-6 sm:p-8 space-y-3">
                    <div className="text-xs text-[var(--text-muted)]">
                      Graphs • Medium • Python 3
                    </div>
                    <div className="text-base font-semibold">Course Schedule Order</div>
                    <p className="text-sm text-[var(--text-secondary)] leading-relaxed">
                      Return a valid topological order for n courses with prerequisites, or an empty
                      array when a cycle prevents completion.
                    </p>
                  </div>
                  <div className="md:col-span-7 p-6 sm:p-8 bg-[#12161b] text-[#e5e7eb] font-mono-num text-xs leading-relaxed">
                    <div className="text-[#9ca3af] mb-3 flex justify-between">
                      <span>solution.py</span>
                      <span className="text-[#34d399]">Sample tests: 4 / 4 passed</span>
                    </div>
                    <pre className="overflow-x-auto m-0">
{`def find_order(n: int, prereqs: list[list[int]]) -> list[int]:
    indegree = [0] * n
    graph = [[] for _ in range(n)]
    for dest, src in prereqs:
        graph[src].append(dest)
        indegree[dest] += 1`}
                    </pre>
                  </div>
                </div>
              )}
            </div>
          </div>
        </section>

        <section
          id="how-it-works"
          className="py-20 sm:py-24 px-4 sm:px-6 border-b border-[var(--border-subtle)] scroll-mt-16"
        >
          <div className="max-w-5xl mx-auto">
            <div className="max-w-xl mb-14">
              <div className="text-xs font-medium uppercase tracking-wider text-[var(--accent-primary)]">
                How PrepPilot Works
              </div>
              <h2 className="font-editorial text-3xl sm:text-4xl mt-2">
                A simple rhythm you can stick with every week.
              </h2>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-8">
              {[
                {
                  num: "01",
                  title: "Set your target",
                  body: "Pick your engineering branch, target role, and interview round in under a minute.",
                },
                {
                  num: "02",
                  title: "Answer naturally",
                  body: "Respond by text, voice, or camera inside a quiet, timed interview room.",
                },
                {
                  num: "03",
                  title: "Read clear feedback",
                  body: "Review 0–10 rubric scores, speaking pace, filler words, and specific gaps.",
                },
                {
                  num: "04",
                  title: "Track real growth",
                  body: "Save every session privately, export PDF reports, and revisit weak subjects.",
                },
              ].map((step) => (
                <div key={step.num} className="pt-5 border-t border-[var(--border-strong)] space-y-2">
                  <div className="font-mono-num text-xs text-[var(--accent-primary)]">{step.num}</div>
                  <h3 className="text-base font-semibold">{step.title}</h3>
                  <p className="text-sm text-[var(--text-secondary)] leading-relaxed">{step.body}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section
          id="features"
          className="py-20 sm:py-24 px-4 sm:px-6 border-b border-[var(--border-subtle)] bg-[var(--bg-surface)] scroll-mt-16"
        >
          <div className="max-w-5xl mx-auto">
            <div className="max-w-xl mb-12">
              <div className="text-xs font-medium uppercase tracking-wider text-[var(--accent-primary)]">
                Main Features
              </div>
              <h2 className="font-editorial text-3xl sm:text-4xl mt-2">
                Focused tools for every placement stage.
              </h2>
            </div>

            <div className="divide-y divide-[var(--border-subtle)] border-t border-b border-[var(--border-subtle)]">
              {FEATURE_ROWS.map((row) => (
                <div
                  key={row.category}
                  className="py-7 grid grid-cols-1 md:grid-cols-12 gap-3 md:gap-8 items-baseline"
                >
                  <div className="md:col-span-3 flex items-center gap-2.5">
                    <span className="text-sm font-semibold">{row.category}</span>
                    {row.status === "Live" && (
                      <span className="pp-badge pp-badge-accent text-[11px]">Live</span>
                    )}
                  </div>
                  <div className="md:col-span-9 space-y-1.5">
                    <h3 className="text-base font-medium text-[var(--text-primary)]">{row.title}</h3>
                    <p className="text-sm text-[var(--text-secondary)] leading-relaxed max-w-2xl">
                      {row.description}
                    </p>
                  </div>
                </div>
              ))}
            </div>

            <div className="mt-14 grid grid-cols-1 md:grid-cols-3 gap-8">
              {SUBJECT_STREAMS.map((stream) => (
                <div key={stream.group} className="space-y-3">
                  <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                    {stream.group}
                  </div>
                  <ul className="space-y-1.5 m-0 p-0 list-none text-sm text-[var(--text-secondary)]">
                    {stream.topics.map((topic) => (
                      <li key={topic}>{topic}</li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section
          id="students"
          className="py-20 sm:py-24 px-4 sm:px-6 border-b border-[var(--border-subtle)] scroll-mt-16"
        >
          <div className="max-w-5xl mx-auto grid grid-cols-1 lg:grid-cols-12 gap-10 items-start">
            <div className="lg:col-span-5 space-y-3">
              <div className="text-xs font-medium uppercase tracking-wider text-[var(--accent-primary)]">
                Who It Is For
              </div>
              <h2 className="font-editorial text-3xl sm:text-4xl">
                Built around how engineering students actually prepare.
              </h2>
              <p className="text-sm text-[var(--text-secondary)] leading-relaxed">
                Whether you are preparing for summer internships, final-year campus placements, or
                your first off-campus role, PrepPilot respects your time and privacy.
              </p>
            </div>

            <div className="lg:col-span-7 divide-y divide-[var(--border-subtle)] border-t border-[var(--border-subtle)]">
              {[
                {
                  title: "B.Tech students across branches",
                  body: "Tailored beyond CSE to support ECE, EEE, Mechanical, Civil, and custom graduate job roles.",
                },
                {
                  title: "Honest feedback, zero gimmicks",
                  body: "We measure speech pace, filler words, and camera framing—never speculative facial emotion or personality scores.",
                },
                {
                  title: "Private accounts and real metrics",
                  body: "Your sessions stay private, and your dashboard shows only scores earned from interviews you actually finished.",
                },
              ].map((item) => (
                <div key={item.title} className="py-5 space-y-1">
                  <h3 className="text-sm font-semibold">{item.title}</h3>
                  <p className="text-sm text-[var(--text-secondary)] leading-relaxed">{item.body}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section
          id="faq"
          className="py-20 sm:py-24 px-4 sm:px-6 border-b border-[var(--border-subtle)] bg-[var(--bg-surface)] scroll-mt-16"
        >
          <div className="max-w-3xl mx-auto">
            <div className="mb-10">
              <div className="text-xs font-medium uppercase tracking-wider text-[var(--accent-primary)]">
                FAQ
              </div>
              <h2 className="font-editorial text-3xl sm:text-4xl mt-2">Common questions</h2>
            </div>

            <div className="divide-y divide-[var(--border-subtle)] border-t border-b border-[var(--border-subtle)]">
              {FAQ_ITEMS.map((item, idx) => {
                const isOpen = openFaq === idx;
                return (
                  <div key={item.q} className="py-5">
                    <button
                      type="button"
                      onClick={() => setOpenFaq(isOpen ? null : idx)}
                      aria-expanded={isOpen}
                      className="w-full flex items-center justify-between gap-4 text-left text-sm sm:text-base font-medium cursor-pointer"
                    >
                      <span>{item.q}</span>
                      <ChevronDown
                        className={`w-4 h-4 shrink-0 text-[var(--text-muted)] transition-transform ${
                          isOpen ? "rotate-180" : ""
                        }`}
                      />
                    </button>
                    {isOpen && (
                      <p className="mt-3 text-sm text-[var(--text-secondary)] leading-relaxed pr-8">
                        {item.a}
                      </p>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        <section className="py-20 px-4 sm:px-6">
          <div className="max-w-4xl mx-auto flex flex-col sm:flex-row sm:items-end justify-between gap-6">
            <div className="space-y-2 max-w-lg">
              <h2 className="font-editorial text-3xl sm:text-4xl">
                Ready for your first practice round?
              </h2>
              <p className="text-sm text-[var(--text-secondary)]">
                Create a free student workspace or try a quick interview immediately.
              </p>
            </div>
            <div className="flex items-center gap-3 shrink-0">
              <Link to={user ? "/app" : "/register"} className="pp-btn-primary px-5 py-3">
                Start Practising
                <ArrowRight className="w-4 h-4" />
              </Link>
              {!user && (
                <Link to="/interview" className="pp-btn-secondary px-5 py-3">
                  Try Guest Mode
                </Link>
              )}
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-[var(--border-subtle)] bg-[var(--bg-surface)] py-8 px-4 sm:px-6">
        <div className="max-w-6xl mx-auto flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="flex items-center gap-2.5">
            <BrandMark size={20} />
            <span className="text-sm font-semibold">PrepPilot</span>
            <span className="text-xs text-[var(--text-muted)]">
              • Your Personal AI Interview Coach
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-6 text-xs text-[var(--text-secondary)]">
            <a href="#how-it-works" className="hover:text-[var(--text-primary)] whitespace-nowrap">
              How It Works
            </a>
            <a href="#features" className="hover:text-[var(--text-primary)] whitespace-nowrap">
              Features
            </a>
            <Link to="/login" className="hover:text-[var(--text-primary)] whitespace-nowrap">
              Log in
            </Link>
            <span className="text-[var(--text-muted)]">© {new Date().getFullYear()} PrepPilot AI</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
