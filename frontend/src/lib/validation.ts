import { z } from "zod";

/** Mirrors the API rules for NEW passwords (bcrypt reads at most 72 bytes). */
export const PASSWORD_MIN = 8;
export const PASSWORD_MAX_BYTES = 72;

const utf8Length = (value: string) => new TextEncoder().encode(value).length;

export const newPasswordSchema = z
  .string()
  .min(PASSWORD_MIN, `Password must be at least ${PASSWORD_MIN} characters`)
  .refine((v) => utf8Length(v) <= PASSWORD_MAX_BYTES, "Password is too long")
  .refine((v) => v.trim().length > 0, "Password cannot be blank");

// Login stays lenient so accounts created before the 8-character rule work.
export const loginSchema = z.object({
  email: z.email("Invalid email address"),
  password: z.string().min(1, "Enter your password"),
});

export type LoginFormData = z.infer<typeof loginSchema>;

export const signupSchema = z.object({
  email: z.email("Invalid email address"),
  password: newPasswordSchema,
  name: z
    .string()
    .trim()
    .min(1, "Enter your name")
    .max(80, "Name must be at most 80 characters"),
});

export type SignupFormData = z.infer<typeof signupSchema>;
