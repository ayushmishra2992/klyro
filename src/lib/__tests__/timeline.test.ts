import { describe, expect, it } from "vitest";
import { buildTimeline, formatClock, percentAt } from "@/lib/timeline";
import type { AnswerMeta } from "@/lib/answerTiming";

const meta: AnswerMeta = {
  mode: "voice",
  latency_ms: 1500,
  duration_ms: 20000,
  word_count: 12,
  pauses: [{ at_ms: 6000, length_ms: 3200 }],
  segments: [
    { t_ms: 1500, text: "So basically" },
    { t_ms: 4000, text: "we used WebSockets" },
    { t_ms: 9200, text: "and um batched writes. I like it" },
  ],
};

describe("buildTimeline", () => {
  it("orders first-word, pause and filler markers by time", () => {
    const t = buildTimeline(meta)!;
    expect(t.durationMs).toBe(20000);
    expect(t.markers.map((m) => [m.type, m.atMs])).toEqual([
      ["first_word", 1500],
      ["filler", 1500],
      ["pause", 6000],
      ["filler", 9200],
    ]);
    expect(t.markers[1].label).toContain("basically");
    // "like" is not counted as a filler.
    expect(t.markers.filter((m) => m.label.includes("like"))).toHaveLength(0);
  });

  it("returns null for typed or missing timing", () => {
    expect(buildTimeline(null)).toBeNull();
    expect(buildTimeline({ ...meta, mode: "typed" })).toBeNull();
  });
});

describe("helpers", () => {
  it("formats clock time and clamps positions", () => {
    expect(formatClock(65_400)).toBe("1:05");
    expect(percentAt(5000, 20000)).toBe(25);
    expect(percentAt(50000, 20000)).toBe(100);
    expect(percentAt(10, 0)).toBe(0);
  });
});
