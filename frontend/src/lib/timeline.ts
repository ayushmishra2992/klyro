/**
 * Turns stored answer timing (answer_meta) into a replay timeline.
 * Pure and deterministic so it can be unit-tested.
 */
import type { AnswerMeta } from "@/lib/answerTiming";

/** Mirrors the backend list. "like" is excluded: usually not a filler. */
export const FILLER_WORDS = ["um", "uh", "erm", "hmm", "you know", "basically", "actually", "sort of", "kind of", "i mean"];

export type MarkerType = "first_word" | "pause" | "filler";

export interface TimelineMarker {
  type: MarkerType;
  atMs: number;
  lengthMs?: number;
  label: string;
}

export interface Timeline {
  durationMs: number;
  segments: { atMs: number; text: string }[];
  markers: TimelineMarker[];
}

function fillersIn(text: string): string[] {
  const lower = ` ${text.toLowerCase().replace(/[^a-z' ]/g, " ")} `;
  return FILLER_WORDS.filter((f) => lower.includes(` ${f} `));
}

export function buildTimeline(meta: AnswerMeta | null | undefined): Timeline | null {
  if (!meta || meta.mode !== "voice" || !meta.duration_ms) return null;

  const markers: TimelineMarker[] = [];
  if (meta.latency_ms != null) {
    markers.push({
      type: "first_word",
      atMs: meta.latency_ms,
      label: `Started speaking after ${(meta.latency_ms / 1000).toFixed(1)}s`,
    });
  }
  for (const p of meta.pauses) {
    markers.push({
      type: "pause",
      atMs: p.at_ms,
      lengthMs: p.length_ms,
      label: `Pause of ${(p.length_ms / 1000).toFixed(1)}s`,
    });
  }
  for (const s of meta.segments) {
    for (const f of fillersIn(s.text)) {
      markers.push({ type: "filler", atMs: s.t_ms, label: `Filler: “${f}”` });
    }
  }
  markers.sort((a, b) => a.atMs - b.atMs);

  return {
    durationMs: meta.duration_ms,
    segments: meta.segments.map((s) => ({ atMs: s.t_ms, text: s.text })),
    markers,
  };
}

export function formatClock(ms: number): string {
  const total = Math.max(0, Math.round(ms / 1000));
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")}`;
}

/** Position on the bar, clamped to 0–100%. */
export function percentAt(ms: number, durationMs: number): number {
  if (!durationMs) return 0;
  return Math.max(0, Math.min(100, (ms / durationMs) * 100));
}
