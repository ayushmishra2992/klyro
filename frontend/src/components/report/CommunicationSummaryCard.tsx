import { MessageCircle } from "lucide-react";

import type { CommunicationSummary } from "@/types/interview";

/** Interview-level delivery summary (stat tiles; values as text). */
export default function CommunicationSummaryCard({ summary }: { summary: CommunicationSummary | null | undefined }) {
  if (!summary) return null;

  const tiles = [
    { label: "Average pace", value: summary.average_wpm != null ? `${summary.average_wpm} wpm` : "—" },
    { label: "Long pauses (3s+)", value: summary.voice_answers ? String(summary.long_pauses) : "—" },
    { label: "Filler words (min.)", value: String(summary.filler_count) },
    { label: "Main point came late", value: `${summary.main_point_late} of ${summary.answers}` },
  ];

  const lengthNote =
    summary.answers_too_long || summary.answers_too_short
      ? `${summary.answers_too_long} answer(s) ran over and ${summary.answers_too_short} came in under the 30–90 second target.`
      : "All answers were within the 30–90 second target.";

  return (
    <section className="k-card p-6" aria-labelledby="communication-heading">
      <div className="flex items-center gap-3">
        <div className="rounded-xl bg-primary/10 p-2.5">
          <MessageCircle className="h-5 w-5 text-brand" />
        </div>
        <div>
          <h2 id="communication-heading" className="text-lg font-semibold">
            Communication
          </h2>
          <p className="text-sm text-muted-foreground">How you delivered your answers — not how you sounded.</p>
        </div>
      </div>

      <dl className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
        {tiles.map((t) => (
          <div key={t.label} className="rounded-xl bg-secondary p-3">
            <dt className="text-xs text-muted-foreground">{t.label}</dt>
            <dd className="mt-1 text-lg font-semibold tabular-nums">{t.value}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-3 text-sm text-muted-foreground">{lengthNote}</p>
      <p className="mt-2 text-xs text-muted-foreground">
        Approximate, measured in your browser. Klyro never judges confidence, personality or honesty from your voice.
      </p>
    </section>
  );
}
