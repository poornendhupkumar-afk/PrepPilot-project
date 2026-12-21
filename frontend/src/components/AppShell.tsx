import { useEffect, useRef, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  ChevronDown,
  LogOut,
  Menu,
  Moon,
  Play,
  Settings,
  Sun,
  X,
} from "lucide-react";
import { BrandMark } from "./BrandMark";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { useToast } from "../context/ToastContext";

const PRACTICE_PATHS = [
  "/app/practice",
  "/app/interviews",
  "/app/coding",
  "/app/project-defence",
  "/app/resume",
];

const LEARNING_PATHS = [
  "/app/learning",
  "/app/technical",
  "/app/hr",
  "/app/roadmap",
  "/app/campus",
];

const PRACTICE_TABS = [
  { to: "/app/interviews", label: "Mock Interview" },
  { to: "/app/coding", label: "Coding Lab" },
  { to: "/app/project-defence", label: "Project Defence" },
  { to: "/app/resume", label: "Resume Analyzer" },
];

const LEARNING_TABS = [
  { to: "/app/technical", label: "Technical Subjects" },
  { to: "/app/hr", label: "HR Preparation" },
  { to: "/app/roadmap", label: "Study Roadmap" },
  { to: "/app/campus", label: "Campus Drives" },
];

export function AppShell() {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const { notify } = useToast();
  const navigate = useNavigate();
  const location = useLocation();

  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [profileMenuOpen, setProfileMenuOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement | null>(null);

  const isPracticeSection = PRACTICE_PATHS.some((p) => location.pathname.startsWith(p));
  const isLearningSection = LEARNING_PATHS.some((p) => location.pathname.startsWith(p));

  const initials = (user?.fullName || "U")
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join("");

  useEffect(() => {
    function handleOutsideClick(e: MouseEvent) {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setProfileMenuOpen(false);
      }
    }
    function handleEsc(e: KeyboardEvent) {
      if (e.key === "Escape") {
        setProfileMenuOpen(false);
        setMobileMenuOpen(false);
      }
    }
    document.addEventListener("mousedown", handleOutsideClick);
    document.addEventListener("keydown", handleEsc);
    return () => {
      document.removeEventListener("mousedown", handleOutsideClick);
      document.removeEventListener("keydown", handleEsc);
    };
  }, []);

  async function handleLogout() {
    setProfileMenuOpen(false);
    setMobileMenuOpen(false);
    await logout();
    notify("You have been signed out.", "info");
    navigate("/login", { replace: true });
  }

  const navLinkClass = (active: boolean) =>
    `px-3 py-1.5 rounded-md text-sm font-medium whitespace-nowrap transition-colors ${
      active
        ? "text-[var(--text-primary)] bg-[var(--bg-subtle)]"
        : "text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-subtle)]/60"
    }`;

  return (
    <div className="min-h-screen flex flex-col bg-[var(--bg-canvas)] text-[var(--text-primary)]">
      <header className="sticky top-0 z-50 h-16 bg-[var(--bg-canvas)]/92 backdrop-blur-md border-b border-[var(--border-subtle)]">
        <div className="max-w-6xl mx-auto h-full px-4 sm:px-6 grid grid-cols-[1fr_auto] md:grid-cols-[1fr_auto_1fr] items-center gap-4">
          <div className="justify-self-start flex items-center gap-2.5 min-w-0">
            <Link to="/app" className="flex items-center gap-2.5 whitespace-nowrap shrink-0">
              <BrandMark size={26} />
              <span className="font-semibold text-[15px] tracking-tight">PrepPilot</span>
            </Link>
          </div>

          <nav
            aria-label="Primary navigation"
            className="hidden md:flex items-center justify-center gap-1.5"
          >
            <NavLink to="/app" end className={({ isActive }) => navLinkClass(isActive)}>
              Dashboard
            </NavLink>
            <Link to="/app/interviews" className={navLinkClass(isPracticeSection)}>
              Practice
            </Link>
            <Link to="/app/technical" className={navLinkClass(isLearningSection)}>
              Learning
            </Link>
            <NavLink
              to="/app/reports"
              className={({ isActive }) => navLinkClass(isActive)}
            >
              Progress
            </NavLink>
          </nav>

          <div className="justify-self-end flex items-center gap-2.5">
            {location.pathname !== "/app/interviews" && (
              <Link to="/app/interviews" className="pp-btn-primary text-xs sm:text-sm py-2 px-3.5 hidden sm:inline-flex">
                <Play className="w-3.5 h-3.5" />
                Start Practice
              </Link>
            )}

            <div className="relative" ref={dropdownRef}>
              <button
                type="button"
                onClick={() => setProfileMenuOpen((open) => !open)}
                aria-expanded={profileMenuOpen}
                aria-label="Account menu"
                className="flex items-center gap-2 pl-1.5 pr-2.5 py-1.5 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] hover:bg-[var(--bg-subtle)] transition-colors cursor-pointer"
              >
                <span className="w-6 h-6 rounded-md bg-[var(--accent-primary)] text-white flex items-center justify-center text-[11px] font-semibold">
                  {initials}
                </span>
                <span className="hidden lg:inline text-xs font-medium max-w-[110px] truncate">
                  {user?.fullName.split(" ")[0]}
                </span>
                <ChevronDown className="w-3.5 h-3.5 text-[var(--text-muted)]" />
              </button>

              {profileMenuOpen && (
                <div className="pp-surface-elevated pp-fade-in absolute right-0 mt-2 w-60 rounded-xl p-1.5 z-50">
                  <div className="px-3 py-2.5 border-b border-[var(--border-subtle)] mb-1">
                    <div className="text-sm font-semibold truncate">{user?.fullName}</div>
                    <div className="text-xs text-[var(--text-muted)] truncate">{user?.email}</div>
                  </div>

                  <Link
                    to="/app/settings"
                    onClick={() => setProfileMenuOpen(false)}
                    className="flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm text-[var(--text-secondary)] hover:bg-[var(--bg-subtle)] hover:text-[var(--text-primary)]"
                  >
                    <Settings className="w-4 h-4" />
                    Profile &amp; Settings
                  </Link>

                  <button
                    type="button"
                    onClick={toggleTheme}
                    className="w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm text-[var(--text-secondary)] hover:bg-[var(--bg-subtle)] hover:text-[var(--text-primary)] cursor-pointer"
                  >
                    <span className="flex items-center gap-2.5">
                      {theme === "dark" ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
                      {theme === "dark" ? "Light Theme" : "Dark Theme"}
                    </span>
                    <span className="text-[11px] text-[var(--text-muted)] capitalize">{theme}</span>
                  </button>

                  <div className="my-1 border-t border-[var(--border-subtle)]" />

                  <button
                    type="button"
                    onClick={handleLogout}
                    className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm text-[var(--status-danger)] hover:bg-[var(--status-danger-soft)] cursor-pointer"
                  >
                    <LogOut className="w-4 h-4" />
                    Sign Out
                  </button>
                </div>
              )}
            </div>

            <button
              type="button"
              onClick={() => setMobileMenuOpen((open) => !open)}
              aria-label={mobileMenuOpen ? "Close navigation menu" : "Open navigation menu"}
              className="md:hidden pp-btn-ghost p-2"
            >
              {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          </div>
        </div>

        {mobileMenuOpen && (
          <div className="md:hidden border-b border-[var(--border-subtle)] bg-[var(--bg-surface)] px-4 py-3 space-y-1 shadow-sm">
            <NavLink
              to="/app"
              end
              onClick={() => setMobileMenuOpen(false)}
              className={({ isActive }) => `block ${navLinkClass(isActive)}`}
            >
              Dashboard
            </NavLink>
            <Link
              to="/app/interviews"
              onClick={() => setMobileMenuOpen(false)}
              className={`block ${navLinkClass(isPracticeSection)}`}
            >
              Practice
            </Link>
            <Link
              to="/app/technical"
              onClick={() => setMobileMenuOpen(false)}
              className={`block ${navLinkClass(isLearningSection)}`}
            >
              Learning
            </Link>
            <NavLink
              to="/app/reports"
              onClick={() => setMobileMenuOpen(false)}
              className={({ isActive }) => `block ${navLinkClass(isActive)}`}
            >
              Progress
            </NavLink>
          </div>
        )}
      </header>

      {(isPracticeSection || isLearningSection) && (
        <div className="relative z-20 border-b border-[var(--border-subtle)] bg-[var(--bg-surface)]/70">
          <div className="max-w-6xl mx-auto px-4 sm:px-6 flex items-center gap-6 overflow-x-auto pp-no-scrollbar">
            {(isPracticeSection ? PRACTICE_TABS : LEARNING_TABS).map((tab) => (
              <NavLink
                key={tab.to}
                to={tab.to}
                className={({ isActive }) =>
                  `py-3 text-sm font-medium whitespace-nowrap border-b-2 transition-colors ${
                    isActive
                      ? "border-[var(--accent-primary)] text-[var(--text-primary)]"
                      : "border-transparent text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                  }`
                }
              >
                {tab.label}
              </NavLink>
            ))}
          </div>
        </div>
      )}

      <main className="relative z-0 flex-1 w-full max-w-6xl mx-auto px-4 sm:px-6 py-8 sm:py-10">
        <Outlet />
      </main>
    </div>
  );
}
