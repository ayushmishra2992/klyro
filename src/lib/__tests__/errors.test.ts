import { describe, expect, it } from "vitest";
import { getErrorMessage, getErrorStatus } from "@/lib/errors";

describe("getErrorMessage", () => {
  it("reads FastAPI string detail", () => {
    expect(getErrorMessage({ response: { data: { detail: "Nope" } } })).toBe("Nope");
  });

  it("reads FastAPI validation detail", () => {
    const err = { response: { data: { detail: [{ msg: "Field required" }] } } };
    expect(getErrorMessage(err)).toBe("Field required");
  });

  it("reads legacy message", () => {
    expect(getErrorMessage({ response: { data: { message: "Exists" } } })).toBe("Exists");
  });

  it("falls back", () => {
    expect(getErrorMessage(new Error("x"), "Fallback")).toBe("Fallback");
    expect(getErrorStatus({ response: { status: 403 } })).toBe(403);
  });
});
