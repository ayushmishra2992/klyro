import { z } from "zod";

export const loginSchema = z.object({
  email: z.email("Invalid email address"),
  password: z
    .string()
    .min(6, "Password must be at least 6 characters"),
});

export type LoginFormData = z.infer<typeof loginSchema>;

export const signupSchema = loginSchema.extend({
  name: z
    .string()
    .min(3, "Username must be at least 3 characters"),
});

export type SignupFormData = z.infer<typeof signupSchema>;
