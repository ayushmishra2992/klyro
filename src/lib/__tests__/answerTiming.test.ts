import { describe, expect, it } from "vitest";
import { buildTypedMeta, buildVoiceMeta, countWords } from "@/lib/answerTiming";

describe("buildVoiceMeta", () => {
  it("records latency, incremental segments, pauses and duration", () => {
    const start = 10_000;
    const meta = buildVoiceMeta(
      start,
      [
        { at: 11_500, text: "We used" },
        { at: 12_000, text: "We used WebSockets" },
        { at: 12_000, text: "We used WebSockets" }, // duplicate snapshot ignored
        { at: 15_500, text: "We used WebSockets and batched writes" },
      ],
      17_000,
      "We used WebSockets and batched writes",
    );
    expect(meta.mode).toBe("voice");
    expect(meta.latency_ms).toBe(1500);
    expect(meta.duration_ms).toBe(7000);
    expect(meta.word_count).toBe(6);
    expect(meta.segments).toEqual([
      { t_ms: 1500, text: "We used" },
      { t_ms: 2000, text: "WebSockets" },
      { t_ms: 5500, text: "and batched writes" },
    ]);
    expect(meta.pauses).toEqual([{ at_ms: 2000, length_ms: 3500 }]);
  });

  it("handles a recogniser rewriting earlier words", () => {
    const meta = buildVoiceMeta(0, [
      { at: 1000, text: "web sockets" },
      { at: 1500, text: "WebSockets are" },
    ], 2000, "WebSockets are");
    expect(meta.segments[1]).toEqual({ t_ms: 1500, text: "WebSockets are" });
  });

  it("has no latency when nothing was said", () => {
    expect(buildVoiceMeta(0, [], 3000, "").latency_ms).toBeNull();
  });
});

describe("buildTypedMeta", () => {
  it("records only time and length", () => {
    expect(buildTypedMeta(1000, 61_000, "one two three")).toEqual({
      mode: "typed",
      latency_ms: null,
      duration_ms: 60_000,
      word_count: 3,
      pauses: [],
      segments: [],
    });
  });

  it("counts words", () => {
    expect(countWords("  a  b\nc ")).toBe(3);
    expect(countWords("   ")).toBe(0);
  });
});
