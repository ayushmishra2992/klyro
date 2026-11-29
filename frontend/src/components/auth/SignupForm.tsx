"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Eye, EyeOff } from "lucide-react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { toast } from "sonner";
import { signup } from "@/services/auth";
import { signupSchema, type SignupFormData } from "@/lib/validation";
import { Button } from "@/components/ui/button";
import { getErrorMessage } from "@/lib/errors";

export default function SignupForm() {
  const router = useRouter();

  
  const [showPassword, setShowPassword] = useState(false);

  const {
    register,

    handleSubmit,

    formState: {
      errors,

      isSubmitting,
    },
  } = useForm<SignupFormData>({
    resolver: zodResolver(signupSchema),
  });

  const onSubmit = async (data: SignupFormData) => {
    try {
      const response = await signup(data);

      if (!response.success) {
        toast.error(response.message || "Unable to create account.");

        return;
      }

      toast.success("Account created successfully.");

      router.replace("/login");
    } catch (error: unknown) {
      toast.error(getErrorMessage(error));
    }
  };

  return (
    <>
      <div className="mb-8 text-center">
        <h2 className="text-2xl font-semibold tracking-tight">Create your account</h2>

        <p className="mt-1 text-muted-foreground">
          Start practicing with an adaptive AI interviewer.
        </p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
        {/* Username  */}
        <div>
          <label className="mb-2 block text-sm font-medium">Name</label>

          <input
            type="text"
            placeholder="Your name"
            aria-label="Name"
            autoComplete="name"
            {...register("name")}
            className="k-input pr-12"
          />

          {errors.name && (
            <p className="mt-2 text-sm text-destructive">
              {errors.name.message}
            </p>
          )}
        </div>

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
              placeholder="At least 8 characters"
              autoComplete="new-password"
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
          {isSubmitting ? "Creating account..." : "Create account"}
        </Button>
      </form>

      <p className="mt-8 text-center text-sm text-muted-foreground">
        Already have an account?{" "}
        <Link
          href="/login"
          className="font-semibold text-brand hover:underline"
        >
          Login
        </Link>
      </p>
    </>
  );
}
