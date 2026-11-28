import { Target } from "lucide-react";

interface Props {
  /** Percentage of the job's required skills found on the resume (0-100). */
  value?: number;
  matched?: number;
  required?: number;
}

/**
 * Role match as a stat tile: one headline number with a single-hue meter.
 * It measures skill overlap only, so it is labelled as such rather than as
 * "hiring readiness".
 */
export default function ReadinessGauge({ value = 0, matched, required }: Props) {
  const pct = Math.max(0, Math.min(100, Math.round(value)));
  return (
    <section className="k-card p-6" aria-labelledby="role-match-heading">
      <div className="flex items-center gap-3">
        <div className="rounded-xl bg-primary/10 p-2.5">
          <Target className="h-5 w-5 text-brand" />
        </div>
        <h2 id="role-match-heading" className="text-lg font-semibold">
          Role match
        </h2>
      </div>

      <p className="mt-5 text-5xl font-semibold tabular-nums">
        {pct}
        <span className="text-2xl text-muted-foreground">%</span>
      </p>
      <div
        className="mt-4 h-2 w-full rounded-full bg-secondary"
        role="meter"
        aria-label="Role match"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={pct}
      >
        <div className="h-2 rounded-full" style={{ width: `${pct}%`, background: "var(--chart-1)" }} />
      </div>
      <p className="mt-3 text-sm text-muted-foreground">
        {required
          ? `${matched ?? 0} of ${required} required skills from the job description appear on your resume.`
          : "Share of the job's required skills that appear on your resume. Run an analysis to calculate it."}
      </p>
    </section>
  );
}
