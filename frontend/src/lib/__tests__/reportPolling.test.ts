import { describe, expect, it } from "vitest";
import { MAX_POLL_MS, nextPollDelay } from "@/services/report";

describe("report polling backoff", () => {
  it("backs off 1s, 2s, 4s, 8s then caps at 10s", () => {
    expect([0, 1, 2, 3, 4, 9].map(nextPollDelay)).toEqual([1000, 2000, 4000, 8000, 10000, 10000]);
  });

  it("stops after about three minutes", () => {
    expect(MAX_POLL_MS).toBe(180000);
  });
});
