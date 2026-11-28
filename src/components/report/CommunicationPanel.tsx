import { MessageCircle } from "lucide-react";

import type { Evaluation } from "@/types/interview";

const STRUCTURE = { clear: "Clear structure", partially_clear: "Partly structured", unstructured: "Unstructured" };
const MAIN_POINT = { early: "Main point stated early", late: "Main point came late", never: "Main point unclear" };
const ADDRESSED = { fully: "Answered the question", partially: "Partly answered the question", no: "Didn't answer the question" };
const LENGTH = { short: "Shorter than 30–90s target", ok: "Within 30–90s target", long: "Longer than 30–90s target" };

/** Delivery feedback for one answer. Describes the answer, never the person. */
export default function CommunicationPanel({ evaluation }: { evaluation: Evaluation }) {
  const m = evaluation.communication_metrics;
  const c = evaluation.communication;
  if (!m && !c) return null;

  const facts: string[] = [];
  if (m?.duration_seconds != null) facts.push(`${Math.round(m.duration_seconds)}s answer`);
  if (m?.time_to_first_word_seconds != null) facts.push(`${m.time_to_first_word_seconds}s before first word`);
  if (m?.words_per_minute != null) facts.push(`${m.words_per_minute} words/min`);
  if (m && m.mode === "voice") facts.push(`${m.long_pauses} long ${m.long_pauses === 1 ? "pause" : "pauses"}`);
  if (m) facts.push(`${m.filler_count}+ filler ${m.filler_count === 1 ? "word" : "words"}`);
  if (m?.length) facts.push(LENGTH[m.length]);

  return (
    <div className="rounded-xl border border-border p-4">
      <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
        <MessageCircle className="h-3.5 w-3.5" aria-hidden /> Communication
      </h4>

      {c && (
        <div className="mt-2 flex flex-wrap gap-2">
          <span className="k-chip">{STRUCTURE[c.structure]}</span>
          <span className="k-chip">{MAIN_POINT[c.main_point]}</span>
          <span className="k-chip">{ADDRESSED[c.addressed_question]}</span>
        </div>
      )}

      {facts.length > 0 && <p className="mt-3 text-sm text-muted-foreground">{facts.join(" · ")}</p>}

      {c?.notes?.length ? (
        <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
          {c.notes.map((n) => (
            <li key={n}>{n}</li>
          ))}
        </ul>
      ) : null}

      {c?.tips?.length ? (
        <div className="mt-3">
          <p className="text-xs font-medium text-muted-foreground">Try next time</p>
          <ul className="mt-1 list-disc space-y-1 pl-5 text-sm">
            {c.tips.map((t) => (
              <li key={t}>{t}</li>
            ))}
          </ul>
        </div>
      ) : null}

      <p className="mt-3 text-xs text-muted-foreground">
        Timing is approximate (measured in your browser). Filler counts are a minimum — some browsers drop
        &ldquo;um&rdquo; and &ldquo;uh&rdquo; from the transcript.
      </p>
    </div>
  );
}
