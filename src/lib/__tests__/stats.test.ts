import { describe, expect, it } from "vitest";
import { averageScore, bestScore, completedScores } from "@/lib/stats";

const items = [{ score: 80 }, { score: null }, { score: 60.4 }, {}];

describe("stats", () => {
  it("ignores interviews without a score", () => {
    expect(completedScores(items)).toEqual([80, 60.4]);
  });

  it("averages only completed interviews", () => {
    expect(averageScore(items)).toBe(70);
  });

  it("best score is the maximum, not the average", () => {
    expect(bestScore(items)).toBe(80);
  });

  it("handles empty history", () => {
    expect(averageScore([])).toBe(0);
    expect(bestScore([])).toBe(0);
  });
});
