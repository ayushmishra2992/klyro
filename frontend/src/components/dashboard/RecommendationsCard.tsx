"use client";

import { Compass } from "lucide-react";

import type { SkillRecommendation } from "@/types/skills";

interface Props {
  recommendations: SkillRecommendation[];
  loading?: boolean;
}

/** Practice recommendations derived from the user's own past assessments. */
export default function RecommendationsCard({ recommendations, loading }: Props) {
  return (
    <section className="k-card p-6" aria-labelledby="recommendations-heading">
      <div className="flex items-center gap-3">
        <div className="rounded-xl bg-primary/10 p-2.5">
          <Compass className="h-5 w-5 text-brand" />
        </div>
        <div>
          <h2 id="recommendations-heading" className="text-lg font-semibold">
            Recommended practice
          </h2>
          <p className="text-sm text-muted-foreground">Based on your previous interview results.</p>
        </div>
      </div>

      {loading ? (
        <div className="mt-6 h-24 animate-pulse rounded-xl bg-secondary" />
      ) : recommendations.length === 0 ? (
        <p className="mt-6 rounded-xl border border-dashed border-border bg-secondary p-6 text-center text-sm text-muted-foreground">
          No recommendations yet. They appear after your first completed interview.
        </p>
      ) : (
        <ol className="mt-4 space-y-3">
          {recommendations.map((rec, index) => (
            <li key={rec.skill} className="rounded-xl bg-secondary p-4">
              <div className="flex items-start gap-3">
                <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary text-xs font-semibold text-primary-foreground">
                  {index + 1}
                </span>
                <div className="min-w-0">
                  <p className="font-medium">{rec.action}</p>
                  {rec.reasons.length > 0 && (
                    <p className="mt-1 text-sm text-muted-foreground">Why: {rec.reasons.join("; ")}.</p>
                  )}
                </div>
              </div>
            </li>
          ))}
        </ol>
      )}
      <p className="mt-4 text-xs text-muted-foreground">
        Your next interview for a matching role will prioritise these skills automatically.
      </p>
    </section>
  );
}
