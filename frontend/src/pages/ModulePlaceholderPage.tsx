import { Link } from "react-router-dom";
import { ArrowRight } from "lucide-react";

interface ModulePlaceholderProps {
  phase: string;
  title: string;
  description: string;
  capabilities: string[];
  recommendedCategory?: string;
}

export function ModulePlaceholderPage({
  phase,
  title,
  description,
  capabilities,
  recommendedCategory = "technical",
}: ModulePlaceholderProps) {
  return (
    <div className="max-w-3xl mx-auto space-y-8 pp-fade-in">
      <div className="space-y-2 pb-6 border-b border-[var(--border-subtle)]">
        <div className="text-xs font-medium uppercase tracking-wider text-[var(--accent-primary)]">
          {phase} • Upcoming Workspace
        </div>
        <h1 className="font-editorial text-3xl sm:text-4xl">{title}</h1>
        <p className="text-sm text-[var(--text-secondary)] leading-relaxed max-w-2xl">
          {description}
        </p>
      </div>

      <div className="space-y-3">
        <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
          Included in this workspace
        </div>
        <div className="divide-y divide-[var(--border-subtle)] border-t border-b border-[var(--border-subtle)]">
          {capabilities.map((item, idx) => (
            <div key={item} className="py-3.5 flex items-baseline gap-4 text-sm">
              <span className="font-mono-num text-xs text-[var(--text-muted)]">
                0{idx + 1}
              </span>
              <span className="text-[var(--text-secondary)]">{item}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <Link
          to={`/app/interviews?category=${recommendedCategory}`}
          className="pp-btn-primary"
        >
          Practise in Mock Interview Studio
          <ArrowRight className="w-4 h-4" />
        </Link>
        <Link to="/app" className="pp-btn-secondary">
          Back to Dashboard
        </Link>
      </div>
    </div>
  );
}
