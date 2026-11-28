"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Eye, EyeOff } from "lucide-react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { toast } from "sonner";
import { login } from "@/services/auth";
import { STORAGE } from "@/constants/storage";
import { clearSession, useAuth } from "@/providers/AuthProvider";
import { getErrorMessage } from "@/lib/errors";
import { loginSchema, type LoginFormData } from "@/lib/validation";
import { Button } from "@/components/ui/button";

export default function LoginForm() {
  const router = useRouter();
  const { refreshUser } = useAuth();
  const [showPassword, setShowPassword] = useState(false);
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormData>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (data: LoginFormData) => {
    try {
      const response = await login(data);

      if (!response.success) {
        toast.error(response.message || "Invalid email or password.");
        return;
      }
      // Drop any cached data from a previous account on this browser.
      clearSession();
      localStorage.setItem(STORAGE.ACCESS_TOKEN, response.access_token);

      await refreshUser();
      toast.success("Login successful!");
      router.replace("/dashboard");
    } catch (error: unknown) {
      toast.error(getErrorMessage(error));
    }
  };

  return (
    <>
      <div className="mb-8 text-center">
        <h2 className="text-2xl font-semibold tracking-tight">Welcome back</h2>

        <p className="mt-1 text-muted-foreground">
          Sign in to continue your preparation.
        </p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
        {/* EMAIL */}

        <div>
          <label className="mb-2 block text-sm font-medium">Email</label>
          <input
            type="email"
            placeholder="you@example.com"
            aria-label="Email"
            autoComplete="email"
            {...register("email")}
            className="k-input"
          />

          {errors.email && (
            <p className="mt-2 text-sm text-destructive">{errors.email.message}</p>
          )}
        </div>

        {/* PASSWORD */}

        <div>
          <label className="mb-2 block text-sm font-medium">Password</label>
          <div className="relative">
            <input
              type={showPassword ? "text" : "password"}
              placeholder="Enter your password"
              aria-label="Password"
              {...register("password")}
              className="k-input pr-12"
            />

            <button
              type="button"
              onClick={() => setShowPassword(!showPassword)}
              aria-label={showPassword ? "Hide password" : "Show password"}
              className="absolute right-4 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
            >
              {showPassword ? <EyeOff size={20} /> : <Eye size={20} />}
            </button>
          </div>

          {errors.password && (
            <p className="mt-2 text-sm text-destructive">
              {errors.password.message}
            </p>
          )}
        </div>

        <Button
          type="submit"
          disabled={isSubmitting}
          className="h-11 w-full cursor-pointer rounded-xl"
        >
          {isSubmitting ? "Signing in..." : "Log in"}
        </Button>
      </form>

      <p className="mt-8 text-center text-sm text-muted-foreground">
        Don&apos;t have an account?{" "}
        <Link
          href="/signup"
          className="font-semibold text-brand hover:underline"
        >
          Register
        </Link>
      </p>
    </>
  );
}
