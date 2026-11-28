import { describe, expect, it } from "vitest";
import { loginSchema, signupSchema } from "@/lib/validation";

describe("password rules", () => {
  const base = { email: "a@example.com", name: "Ann" };

  it("requires 8+ characters for new accounts", () => {
    expect(signupSchema.safeParse({ ...base, password: "short12" }).success).toBe(false);
    expect(signupSchema.safeParse({ ...base, password: "longenough" }).success).toBe(true);
  });

  it("rejects passwords over bcrypt's 72-byte limit", () => {
    expect(signupSchema.safeParse({ ...base, password: "é".repeat(37) }).success).toBe(false); // 74 bytes
    expect(signupSchema.safeParse({ ...base, password: "a".repeat(72) }).success).toBe(true);
  });

  it("lets existing short passwords log in", () => {
    expect(loginSchema.safeParse({ email: "a@example.com", password: "abc123" }).success).toBe(true);
  });
});
