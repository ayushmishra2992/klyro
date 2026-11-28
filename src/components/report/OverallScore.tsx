interface Props {
  score: number;
  rating: string;
  recommendation: string;
  questions: number;
}

/** Headline result as a stat tile: one number, one meter, two labels. */
export default function OverallScore({ score, rating, recommendation, questions }: Props) {
  const pct = Math.max(0, Math.min(100, Math.round(score)));
  return (
    <section className="k-card p-6" aria-labelledby="overall-heading">
      <h2 id="overall-heading" className="text-sm font-medium text-muted-foreground">
        Overall score
      </h2>
      <p className="mt-2 text-5xl font-semibold tabular-nums">
        {pct}
        <span className="text-2xl text-muted-foreground">/100</span>
      </p>
      <div
        className="mt-4 h-2 w-full rounded-full bg-secondary"
        role="meter"
        aria-label="Overall score"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={pct}
      >
        <div className="h-2 rounded-full" style={{ width: `${pct}%`, background: "var(--chart-1)" }} />
      </div>
      <dl className="mt-5 grid grid-cols-3 gap-3 text-sm">
        <div>
          <dt className="text-muted-foreground">Rating</dt>
          <dd className="font-semibold">{rating}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">Recommendation</dt>
          <dd className="font-semibold">{recommendation}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">Questions</dt>
          <dd className="font-semibold">{questions}</dd>
        </div>
      </dl>
      <p className="mt-4 text-xs text-muted-foreground">
        The recommendation is an AI practice signal based on this session only, not a hiring decision.
      </p>
    </section>
  );
}
