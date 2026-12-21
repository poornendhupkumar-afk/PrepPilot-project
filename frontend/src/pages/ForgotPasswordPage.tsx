import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, KeyRound, Loader2 } from "lucide-react";
import { BrandMark } from "../components/BrandMark";
import { apiFetch, ApiError } from "../lib/api";
import { useToast } from "../context/ToastContext";

interface ResetRequestResponse {
  status: string;
  message: string;
  devResetToken?: string;
  devNote?: string;
}

export function ForgotPasswordPage() {
  const navigate = useNavigate();
  const { notify } = useToast();

  const [step, setStep] = useState<"request" | "confirm">("request");
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [infoMessage, setInfoMessage] = useState("");
  const [devNote, setDevNote] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleRequest(e: FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await apiFetch<ResetRequestResponse>("/api/v1/auth/password-reset/request", {
        method: "POST",
        body: JSON.stringify({ email: email.trim() }),
      });
      setInfoMessage(res.message);
      if (res.devResetToken) {
        setToken(res.devResetToken);
        setDevNote(res.devNote || "Development mode reset token generated.");
      }
      setStep("confirm");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to request password reset.");
    } finally {
      setLoading(false);
    }
  }

  async function handleConfirm(e: FormEvent) {
    e.preventDefault();
    setError("");
    if (newPassword.length < 8) {
      setError("New password must be at least 8 characters long.");
      return;
    }
    setLoading(true);
    try {
      await apiFetch("/api/v1/auth/password-reset/confirm", {
        method: "POST",
        body: JSON.stringify({ token: token.trim(), newPassword }),
      });
      notify("Password updated. Please sign in with your new password.", "success");
      navigate("/login");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to reset password.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-[var(--bg-canvas)] text-[var(--text-primary)] flex flex-col justify-center px-4 py-12">
      <div className="w-full max-w-md mx-auto">
        <Link to="/" className="inline-flex items-center gap-2.5 mb-8">
          <BrandMark size={28} />
          <span className="font-semibold text-base tracking-tight">
            PrepPilot <span className="text-[var(--accent-primary)]">AI</span>
          </span>
        </Link>

        <div className="pp-surface rounded-xl p-6 sm:p-8">
          <div className="inline-flex items-center gap-2 text-xs font-semibold text-[var(--accent-primary)] mb-2">
            <KeyRound className="w-4 h-4" />
            Account Recovery
          </div>
          <h1 className="text-2xl font-bold">
            {step === "request" ? "Reset your password" : "Enter reset token & new password"}
          </h1>
          <p className="mt-1.5 text-sm text-[var(--text-secondary)]">
            {step === "request"
              ? "Enter the email linked to your PrepPilot account to issue a time-limited reset token."
              : "Paste your reset token and set a new password (minimum 8 characters)."}
          </p>

          {infoMessage && (
            <div className="mt-4 px-3.5 py-2.5 rounded-lg text-xs bg-[var(--accent-primary-soft)] text-[var(--accent-primary-ink)] border border-[var(--accent-primary-border)]">
              {infoMessage}
              {devNote && <div className="mt-1.5 font-mono-num">{devNote}</div>}
            </div>
          )}

          {error && (
            <div
              role="alert"
              className="mt-4 px-3.5 py-2.5 rounded-lg text-sm bg-[var(--status-danger-soft)] text-[var(--status-danger)] border border-[var(--status-danger)]/30"
            >
              {error}
            </div>
          )}

          {step === "request" ? (
            <form onSubmit={handleRequest} className="mt-6 space-y-4">
              <div>
                <label htmlFor="reset-email" className="block text-sm font-medium mb-1.5">
                  Email address
                </label>
                <input
                  id="reset-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@college.edu"
                  className="pp-input"
                />
              </div>
              <button type="submit" disabled={loading} className="pp-btn-primary w-full py-2.5">
                {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : "Request Reset Token"}
              </button>
            </form>
          ) : (
            <form onSubmit={handleConfirm} className="mt-6 space-y-4">
              <div>
                <label htmlFor="reset-token" className="block text-sm font-medium mb-1.5">
                  Reset token
                </label>
                <input
                  id="reset-token"
                  type="text"
                  required
                  value={token}
                  onChange={(e) => setToken(e.target.value)}
                  placeholder="Paste reset token"
                  className="pp-input font-mono-num text-xs"
                />
              </div>
              <div>
                <label htmlFor="reset-new-pw" className="block text-sm font-medium mb-1.5">
                  New password
                </label>
                <input
                  id="reset-new-pw"
                  type="password"
                  required
                  minLength={8}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder="At least 8 characters"
                  className="pp-input"
                />
              </div>
              <button type="submit" disabled={loading} className="pp-btn-primary w-full py-2.5">
                {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : "Update Password"}
              </button>
            </form>
          )}

          <div className="mt-6 text-center">
            <Link
              to="/login"
              className="inline-flex items-center gap-1.5 text-sm text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              Back to sign in
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
