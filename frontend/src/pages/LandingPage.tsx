import { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, ChevronDown, Menu, Moon, Sun, X } from "lucide-react";
import { BrandMark } from "../components/BrandMark";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";

type PreviewMode = "interview" | "defence" | "coding";

const FAQ_ITEMS = [
  {
    q: "Who is PrepPilot for?",
    a: "PrepPilot is made for college students, B.Tech students across all branches, and freshers preparing for internships, campus placements, and their first job interviews.",
  },
  {
    q: "Does PrepPilot judge my facial expressions or emotions?",
    a: "No. We never guess your emotions or confidence from your face. If you turn on your camera, we only check simple things like whether you are in frame, how fast you speak, and how many filler words you use.",
  },
  {
    q: "Can I practise without a camera or microphone?",
    a: "Yes. You can answer by typing, by voice, or with video. Your camera and mic are only used when you choose to record.",
  },
  {
    q: "Can other students see my answers or scores?",
    a: "No. Your account is completely private. Only you can view your saved interviews, resumes, and reports.",
  },
  {
    q: "How are my answers scored?",
    a: "Each answer gets a simple 0 to 10 score based on how clear, accurate, and complete it is—plus short tips on what to add next time.",
  },
];

const FEATURE_ROWS = [
  {
    category: "Mock Interviews",
    title: "Practise by text, voice, or video",
    description:
      "Answer technical, HR, and behavioral questions tailored to your role. Get instant scores and simple tips on both your answer and how you delivered it.",
  },
  {
    category: "Coding Lab",
    title: "Practise coding right in your browser",
    description:
      "Solve placement problems in Python, C, C++, Java, or JavaScript, run test cases, and ask the AI coach for hints without giving away the answer.",
  },
  {
    category: "Project Defence",
    title: "Practise explaining your own projects",
    description:
      "Add your college project and answer the exact follow-up questions interviewers ask about how it works and what you built.",
  },
  {
    category: "Resume & Study",
    title: "Check your resume and revise key topics",
    description:
      "Upload your PDF resume to spot missing skills for a job role, and revise placement subjects across CSE, IT, ECE, EEE, Mechanical, and Civil.",
  },
];

const SUBJECT_STREAMS = [
  {
    group: "CS & IT Subjects",
    topics: ["Data Structures & Coding", "DBMS & SQL", "Operating Systems", "Computer Networks", "OOP Basics"],
  },
  {
    group: "Core Engineering",
    topics: ["Electronics (ECE)", "Electrical (EEE)", "Mechanical", "Civil Engineering"],
  },
  {
    group: "Interview Rounds",
    topics: ["Technical Rounds", "HR & Personal Questions", "Project Q&A", "Stress Test Practice"],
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
        <section className="pt-16 pb-16 sm:pt-24 sm:pb-20 px-4 sm:px-6">
          <div className="max-w-4xl mx-auto">
            <h1 className="font-editorial text-4xl sm:text-6xl leading-[1.08] text-[var(--text-primary)] max-w-2xl">
              Practise for interviews with clear, honest feedback.
            </h1>
            <p className="mt-5 text-base sm:text-lg text-[var(--text-secondary)] leading-relaxed max-w-xl">
              Practise mock interviews, coding questions, and project Q&amp;A in one simple place—built
              for college students and freshers getting ready for placements.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link to={user ? "/app" : "/register"} className="pp-btn-primary px-5 py-3 text-sm">
                Start Practising
                <ArrowRight className="w-4 h-4" />
              </Link>
              <a href="#features" className="pp-btn-secondary px-5 py-3 text-sm">
                See What&apos;s Included
              </a>
            </div>
          </div>
        </section>

        <section className="pb-18 sm:pb-24 px-4 sm:px-6 border-b border-[var(--border-subtle)]">
          <div className="max-w-4xl mx-auto">
            <div className="flex items-center justify-between flex-wrap gap-3 mb-4">
              <span className="text-xs font-medium uppercase tracking-wider text-[var(--text-muted)]">
                Example Preview
              </span>
              <div className="flex items-center gap-5">
                {(
                  [
                    ["interview", "Mock Interview"],
                    ["defence", "Project Q&A"],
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
                  <div className="md:col-span-7 p-6 sm:p-7 space-y-4">
                    <div className="flex items-center justify-between text-xs text-[var(--text-muted)]">
                      <span>Sample Question • Software Developer</span>
                      <span className="font-mono-num">1 of 3</span>
                    </div>
                    <p className="text-base sm:text-lg font-medium leading-relaxed text-[var(--text-primary)]">
                      &ldquo;Tell me about a project you built and one problem you solved while
                      making it.&rdquo;
                    </p>
                    <div className="pt-4 border-t border-[var(--border-subtle)] space-y-1.5">
                      <div className="text-xs text-[var(--text-muted)]">
                        Your spoken answer • Clear pace • 1 filler word
                      </div>
                      <p className="text-sm text-[var(--text-secondary)] leading-relaxed">
                        &ldquo;I built a notes-sharing app for my college class. At first searching
                        notes was slow, so I added subject tags and a search bar so students could
                        find files in seconds...&rdquo;
                      </p>
                    </div>
                  </div>
                  <div className="md:col-span-5 p-6 sm:p-7 bg-[var(--bg-subtle)]/55 space-y-4">
                    <div className="flex items-baseline justify-between">
                      <span className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                        Your Score
                      </span>
                      <span className="font-mono-num text-2xl font-semibold text-[var(--accent-primary)]">
                        8.2 / 10
                      </span>
                    </div>
                    <div className="space-y-2.5 pt-1">
                      {[
                        ["Clear Answer", "8.5"],
                        ["Real Example", "8.0"],
                        ["Speaking Pace", "8.0"],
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
                    <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
                      Tip: Mention how many classmates used the app to make your answer stronger.
                    </p>
                  </div>
                </div>
              )}

              {preview === "defence" && (
                <div className="grid grid-cols-1 md:grid-cols-12 divide-y md:divide-y-0 md:divide-x divide-[var(--border-subtle)]">
                  <div className="md:col-span-7 p-6 sm:p-7 space-y-4">
                    <div className="text-xs text-[var(--text-muted)]">
                      Sample Project • College Attendance App
                    </div>
                    <p className="text-base sm:text-lg font-medium leading-relaxed">
                      &ldquo;Why did you pick this tech stack for your project, and which features
                      did you personally build?&rdquo;
                    </p>
                  </div>
                  <div className="md:col-span-5 p-6 sm:p-7 bg-[var(--bg-subtle)]/55 space-y-3">
                    <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                      What It Helps You Explain
                    </div>
                    <ul className="text-sm text-[var(--text-secondary)] space-y-2 pl-4 m-0 list-disc">
                      <li>Why you chose your tools</li>
                      <li>How your project works step by step</li>
                      <li>Your own contribution to the team</li>
                    </ul>
                  </div>
                </div>
              )}

              {preview === "coding" && (
                <div className="grid grid-cols-1 md:grid-cols-12 divide-y md:divide-y-0 md:divide-x divide-[var(--border-subtle)]">
                  <div className="md:col-span-5 p-6 sm:p-7 space-y-3">
                    <div className="text-xs text-[var(--text-muted)]">
                      Arrays • Easy • Python
                    </div>
                    <div className="text-base font-semibold">Two Sum</div>
                    <p className="text-sm text-[var(--text-secondary)] leading-relaxed">
                      Given a list of numbers and a target sum, return the positions of the two
                      numbers that add up to the target.
                    </p>
                  </div>
                  <div className="md:col-span-7 p-6 sm:p-7 bg-[#12161b] text-[#e5e7eb] font-mono-num text-xs leading-relaxed">
                    <div className="text-[#9ca3af] mb-3 flex justify-between">
                      <span>solution.py</span>
                      <span className="text-[#34d399]">All sample tests passed</span>
                    </div>
                    <pre className="overflow-x-auto m-0">
{`def two_sum(nums, target):
    seen = {}
    for i, num in enumerate(nums):
        if target - num in seen:
            return [seen[target - num], i]
        seen[num] = i`}
                    </pre>
                  </div>
                </div>
              )}
            </div>
          </div>
        </section>

        <section
          id="how-it-works"
          className="py-18 sm:py-22 px-4 sm:px-6 border-b border-[var(--border-subtle)] scroll-mt-16"
        >
          <div className="max-w-4xl mx-auto">
            <div className="max-w-xl mb-12">
              <div className="text-xs font-medium uppercase tracking-wider text-[var(--accent-primary)]">
                How It Works
              </div>
              <h2 className="font-editorial text-3xl sm:text-4xl mt-2">
                Four simple steps to get interview-ready.
              </h2>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-8">
              {[
                {
                  num: "01",
                  title: "Pick your goal",
                  body: "Choose your branch, target role, and interview type in seconds.",
                },
                {
                  num: "02",
                  title: "Answer your way",
                  body: "Type your answer, speak into your mic, or practise on camera.",
                },
                {
                  num: "03",
                  title: "Get clear tips",
                  body: "See your score, speaking speed, and simple advice on what to improve.",
                },
                {
                  num: "04",
                  title: "See your progress",
                  body: "Save past rounds privately, download PDF reports, and improve each week.",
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
          className="py-18 sm:py-22 px-4 sm:px-6 border-b border-[var(--border-subtle)] bg-[var(--bg-surface)] scroll-mt-16"
        >
          <div className="max-w-4xl mx-auto">
            <div className="max-w-xl mb-10">
              <div className="text-xs font-medium uppercase tracking-wider text-[var(--accent-primary)]">
                Features
              </div>
              <h2 className="font-editorial text-3xl sm:text-4xl mt-2">
                Everything you need for placements, kept simple.
              </h2>
            </div>

            <div className="divide-y divide-[var(--border-subtle)] border-t border-b border-[var(--border-subtle)]">
              {FEATURE_ROWS.map((row) => (
                <div
                  key={row.category}
                  className="py-6 grid grid-cols-1 md:grid-cols-12 gap-2 md:gap-8 items-baseline"
                >
                  <div className="md:col-span-3">
                    <span className="text-sm font-semibold">{row.category}</span>
                  </div>
                  <div className="md:col-span-9 space-y-1">
                    <h3 className="text-base font-medium text-[var(--text-primary)]">{row.title}</h3>
                    <p className="text-sm text-[var(--text-secondary)] leading-relaxed max-w-2xl">
                      {row.description}
                    </p>
                  </div>
                </div>
              ))}
            </div>

            <div className="mt-12 grid grid-cols-1 sm:grid-cols-3 gap-8">
              {SUBJECT_STREAMS.map((stream) => (
                <div key={stream.group} className="space-y-2.5">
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
          className="py-18 sm:py-22 px-4 sm:px-6 border-b border-[var(--border-subtle)] scroll-mt-16"
        >
          <div className="max-w-4xl mx-auto grid grid-cols-1 lg:grid-cols-12 gap-10 items-start">
            <div className="lg:col-span-5 space-y-3">
              <div className="text-xs font-medium uppercase tracking-wider text-[var(--accent-primary)]">
                For Students
              </div>
              <h2 className="font-editorial text-3xl sm:text-4xl">
                Built for college students and freshers.
              </h2>
              <p className="text-sm text-[var(--text-secondary)] leading-relaxed">
                Whether you are preparing for internships, campus placements, or your first job,
                PrepPilot keeps practice calm and straightforward.
              </p>
            </div>

            <div className="lg:col-span-7 divide-y divide-[var(--border-subtle)] border-t border-[var(--border-subtle)]">
              {[
                {
                  title: "Works for all engineering branches",
                  body: "Covers CSE, IT, ECE, EEE, Mechanical, Civil, and general fresher job roles.",
                },
                {
                  title: "Helpful feedback, no gimmicks",
                  body: "Focuses on your answers, speaking speed, filler words, and framing—never fake emotion scores.",
                },
                {
                  title: "Private and yours alone",
                  body: "Only you can see your practice sessions, resumes, and scores, and nothing is ever made up.",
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
