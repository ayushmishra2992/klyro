/**
 * Approximate answer timing, captured in the browser.
 *
 * The Web Speech API gives text only (no timestamps), so we record when the
 * transcript changes. Times are relative to the moment the interviewer
 * finished speaking. Values are approximate because recognisers batch results.
 */

export const PAUSE_THRESHOLD_MS = 2000;
const MAX_SEGMENTS = 200;
const MAX_PAUSES = 100;

export interface AnswerMeta {
  mode: "voice" | "typed";
  latency_ms: number | null;
  duration_ms: number;
  word_count: number;
  pauses: { at_ms: number; length_ms: number }[];
  segments: { t_ms: number; text: string }[];
}

export interface TranscriptEvent {
  /** Absolute timestamp (ms) when the transcript changed. */
  at: number;
  /** Full transcript text at that moment. */
  text: string;
}

export function countWords(text: string): number {
  return text.trim() ? text.trim().split(/\s+/).length : 0;
}

/** Build metadata for a spoken answer from transcript-change events. */
export function buildVoiceMeta(startAt: number, events: TranscriptEvent[], submitAt: number, answer: string): AnswerMeta {
  const relative = (t: number) => Math.max(0, Math.round(t - startAt));
  const segments: AnswerMeta["segments"] = [];
  const pauses: AnswerMeta["pauses"] = [];

  let previousText = "";
  let previousAt: number | null = null;

  for (const event of events) {
    const text = event.text.trim();
    if (!text || text === previousText) continue;

    // New words since the previous snapshot (fall back to full text if the
    // recogniser rewrote earlier words).
    const added = text.startsWith(previousText) ? text.slice(previousText.length).trim() : text;
    if (previousAt !== null && event.at - previousAt >= PAUSE_THRESHOLD_MS) {
      pauses.push({ at_ms: relative(previousAt), length_ms: Math.round(event.at - previousAt) });
    }
    if (added) segments.push({ t_ms: relative(event.at), text: added.slice(0, 500) });

    previousText = text;
    previousAt = event.at;
  }

  const firstAt = events.find((e) => e.text.trim())?.at;
  return {
    mode: "voice",
    latency_ms: firstAt !== undefined ? relative(firstAt) : null,
    duration_ms: relative(submitAt),
    word_count: countWords(answer),
    pauses: pauses.slice(0, MAX_PAUSES),
    segments: segments.slice(0, MAX_SEGMENTS),
  };
}

/** Typed answers only carry total time and length. */
export function buildTypedMeta(startAt: number, submitAt: number, answer: string): AnswerMeta {
  return {
    mode: "typed",
    latency_ms: null,
    duration_ms: Math.max(0, Math.round(submitAt - startAt)),
    word_count: countWords(answer),
    pauses: [],
    segments: [],
  };
}
