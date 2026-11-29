import { describe, expect, it } from "vitest";
import { averageByTopic } from "@/components/report/SkillBreakdown";

describe("averageByTopic", () => {
  it("merges follow-ups on the same topic and keeps first-seen order", () => {
    expect(
      averageByTopic([
        { name: "Docker", score: 70 },
        { name: "Docker", score: 80 },
        { name: "FastAPI", score: 90 },
      ]),
    ).toEqual([
      { name: "Docker", score: 75 },
      { name: "FastAPI", score: 90 },
    ]);
  });
});
