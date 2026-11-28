"use client";

import { useState } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";

import { Button } from "@/components/ui/button";
import CommunicationPanel from "@/components/report/CommunicationPanel";
import { buildTimeline, formatClock, percentAt, type MarkerType, type Timeline } from "@/lib/timeline";
import { cn } from "@/lib/utils";
import type { ReportQuestion } from "@/types/interview";

const MARKER: Record<MarkerType, { label: string; color: string }> = {
  first_word: { label: "Started speaking", color: "var(--marker-start)" },
  pause: { label: "Long pause", color: "var(--marker-pause)" },
  filler: { label: "Filler word", color: "var(--marker-filler)" },
};

/** Distinct shape per marker type so colour is never the only cue. */
function MarkerShape({ type, className }: { type: MarkerType; className?: string }) {
  const color = MARKER[type].color;
  if (type === "first_word") return <span className={cn("block h-4 w-0.5", className)} style={{ background: color }} />;
  if (type === "pause") return <span className={cn("block h-2 w-3 rounded-sm", className)} style={{ background: color }} />;
  return (
    <span
      className={cn("block h-2.5 w-2.5 rounded-full ring-2 ring-[var(--card)]", className)}
      style={{ background: color }}
    />
  );
}

function TimelineBar({ timeline }: { timeline: Timeline }) {
  const types = Array.from(new Set(timeline.markers.map((m) => m.type)));
  return (
    <div>
      <div className="relative h-8" role="img" aria-label={`Answer timeline, ${formatClock(timeline.durationMs)} long`}>
        {/* Track */}
        <div className="absolute left-0 right-0 top-1/2 h-1.5 -translate-y-1/2 rounded-full bg-secondary" />
        {/* Speech segments */}
        {timeline.segments.map((s, i) => (
          <span
            key={`seg-${i}`}
            className="absolute top-1/2 h-1.5 w-1 -translate-y-1/2 rounded-full bg-muted-foreground/40"
            style={{ left: `${percentAt(s.atMs, timeline.durationMs)}%` }}
            title={`${formatClock(s.atMs)} — “${s.text}”`}
          />
        ))}
        {/* Markers (hover target larger than the mark) */}
        {timeline.markers.map((m, i) => (
          <span
            key={`m-${i}`}
            className={cn(
              "absolute top-1/2 flex h-6 -translate-y-1/2 items-center justify-center",
              // Pauses start at their position and span their length; point
              // markers are centred on their position.
              m.type !== "pause" && "-translate-x-1/2",
            )}
            style={{
              left: `${percentAt(m.atMs, timeline.durationMs)}%`,
              width:
                m.type === "pause"
                  ? `max(12px, ${percentAt(m.lengthMs ?? 0, timeline.durationMs)}%)`
                  : "16px",
            }}
            title={`${formatClock(m.atMs)} — ${m.label}`}
          >
            {m.type === "pause" ? (
              <span className="block h-2 w-full rounded-sm" style={{ background: MARKER.pause.color }} />
            ) : (
              <MarkerShape type={m.type} />
            )}
          </span>
        ))}
      </div>
      <div className="mt-1 flex justify-between text-[11px] tabular-nums text-muted-foreground">
        <span>0:00</span>
        <span>{formatClock(timeline.durationMs)}</span>
      </div>

      {types.length > 0 && (
        <ul className="mt-2 flex flex-wrap gap-4 text-xs text-muted-foreground" aria-label="Legend">
          {types.map((t) => (
            <li key={t} className="flex items-center gap-1.5">
              <MarkerShape type={t} />
              {MARKER[t].label}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default function ReplayView({ questions }: { questions: ReportQuestion[] }) {
  const [index, setIndex] = useState(0);
  if (!questions.length) return null;

  const q = questions[Math.min(index, questions.length - 1)];
  const ev = q.evaluation;
  const timeline = buildTimeline(q.answer_meta);

  return (
    <section aria-labelledby="replay-heading" className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 id="replay-heading" className="text-lg font-semibold">
          Replay
        </h2>
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="icon"
            className="h-9 w-9"
            aria-label="Previous question"
            disabled={index === 0}
            onClick={() => setIndex((i) => i - 1)}
          >
            <ChevronLeft className="h-4 w-4" />
          </Button>
          <nav className="flex flex-wrap gap-1.5" aria-label="Questions">
            {questions.map((item, i) => (
              <button
                key={item.question_number}
                type="button"
                onClick={() => setIndex(i)}
                aria-current={i === index ? "step" : undefined}
                className={cn(
                  "h-9 min-w-9 rounded-lg border px-2 text-sm font-medium tabular-nums",
                  i === index ? "border-primary bg-primary text-primary-foreground" : "border-border hover:bg-secondary",
                )}
              >
                Q{item.question_number}
              </button>
            ))}
          </nav>
          <Button
            variant="outline"
            size="icon"
            className="h-9 w-9"
            aria-label="Next question"
            disabled={index >= questions.length - 1}
            onClick={() => setIndex((i) => i + 1)}
          >
            <ChevronRight className="h-4 w-4" />
          </Button>
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-[1.5fr_1fr]">
        <div className="k-card space-y-5 p-5">
          <div>
            <p className="text-xs text-muted-foreground">
              Question {q.question_number}
              {q.skill ? ` · ${q.skill}` : ""}
            </p>
            <p className="mt-1 font-medium leading-6">{q.question}</p>
            {q.rationale && <p className="mt-2 text-xs text-muted-foreground">Why it was asked: {q.rationale}</p>}
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Answer timeline</h3>
            {timeline ? (
              <div className="mt-3">
                <TimelineBar timeline={timeline} />
                {timeline.markers.length > 0 && (
                  <ol className="mt-3 space-y-1 text-sm" aria-label="Timeline events">
                    {timeline.markers.map((m, i) => (
                      <li key={i} className="flex items-center gap-2">
                        <span className="w-10 shrink-0 tabular-nums text-muted-foreground">{formatClock(m.atMs)}</span>
                        <MarkerShape type={m.type} />
                        <span>{m.label}</span>
                      </li>
                    ))}
                  </ol>
                )}
                <p className="mt-2 text-xs text-muted-foreground">Approximate times, measured in your browser.</p>
              </div>
            ) : (
              <p className="mt-2 text-sm text-muted-foreground">
                {q.answer_meta?.mode === "typed"
                  ? "Typed answer — no speech timing."
                  : "Timing was not recorded for this answer."}
              </p>
            )}
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Transcript</h3>
            {timeline && timeline.segments.length > 0 ? (
              <ol className="mt-2 space-y-1.5 text-sm leading-6">
                {timeline.segments.map((s, i) => (
                  <li key={i} className="flex gap-3">
                    <span className="w-10 shrink-0 tabular-nums text-muted-foreground">{formatClock(s.atMs)}</span>
                    <span>{s.text}</span>
                  </li>
                ))}
              </ol>
            ) : (
              <p className="mt-2 whitespace-pre-line text-sm leading-6">{q.answer || "No answer recorded."}</p>
            )}
          </div>
        </div>

        <div className="space-y-4">
          <div className="k-card p-5">
            <p className="text-sm text-muted-foreground">Score</p>
            <p className="text-3xl font-semibold tabular-nums">{ev ? `${ev.score}/10` : "—"}</p>
            {ev?.score_explanation && <p className="mt-2 text-sm leading-6">{ev.score_explanation}</p>}
            {ev?.missing_points?.length ? (
              <div className="mt-3">
                <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Missing concepts</p>
                <ul className="mt-1 list-disc space-y-1 pl-5 text-sm">
                  {ev.missing_points.map((m) => (
                    <li key={m}>{m}</li>
                  ))}
                </ul>
              </div>
            ) : null}
          </div>

          {ev && <CommunicationPanel evaluation={ev} />}

          {(ev?.improved_answer || ev?.ideal_answer) && (
            <div className="rounded-xl border border-primary/30 bg-primary/5 p-4">
              <p className="text-xs font-semibold uppercase tracking-wider text-brand">
                {ev?.improved_answer ? "Improved version of your answer" : "Example answer"}
              </p>
              <p className="mt-1.5 text-sm leading-6">{ev?.improved_answer || ev?.ideal_answer}</p>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
