"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Eye, EyeOff } from "lucide-react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { toast } from "sonner";
import { signup } from "@/services/auth";
import { useAuth } from "@/providers/AuthProvider";
import { signupSchema, type SignupFormData } from "@/lib/validation";
import { Button } from "@/components/ui/button";

export default function SignupForm() {
  const router = useRouter();

  const { refreshUser } = useAuth();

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
    } catch (error: any) {
      toast.error(
        error?.response?.data?.message ||
          error?.response?.data?.detail?.[0]?.msg ||
          "Something went wrong.",
      );
    }
  };

  return (
    <>
      <div className="mb-10 text-center">
        <h2 className="text-4xl font-bold">Create Account</h2>

        <p className="mt-3 text-muted-foreground">
          Start preparing for your next interview with AI.
        </p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        {/* Username  */}
        <div>
          <label className="mb-2 block text-sm font-medium">Username</label>

          <input
            type="text"
            placeholder="Enter username"
            {...register("name")}
            className="w-full rounded-2xl border border-border bg-background px-5 py-4 pr-14 text-foreground outline-none transition-all placeholder:text-muted-foreground focus:border-primary"
          />

          {errors.name && (
            <p className="mt-2 text-sm text-red-500">
              {errors.name.message}
            </p>
          )}
        </div>

        {/* EMAIL */}

        <div>
          <label className="mb-2 block text-sm font-medium">Email</label>

          <input
            type="email"
            placeholder="Enter your email"
            {...register("email")}
            className="w-full rounded-2xl border border-border bg-background px-5 py-4 text-foreground outline-none transition-all placeholder:text-muted-foreground focus:border-primary"
          />

          {errors.email && (
            <p className="mt-2 text-sm text-red-500">{errors.email.message}</p>
          )}
        </div>

        {/* PASSWORD */}

        <div>
          <label className="mb-2 block text-sm font-medium">Password</label>

          <div className="relative">
            <input
              type={showPassword ? "text" : "password"}
              placeholder="Enter your password"
              {...register("password")}
              className="w-full rounded-2xl border border-border bg-background px-5 py-4 pr-14 text-foreground outline-none transition-all placeholder:text-muted-foreground focus:border-primary"
            />

            <button
              type="button"
              onClick={() => setShowPassword(!showPassword)}
              className="absolute right-4 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-primary"
            >
              {showPassword ? <EyeOff size={20} /> : <Eye size={20} />}
            </button>
          </div>

          {errors.password && (
            <p className="mt-2 text-sm text-red-500">
              {errors.password.message}
            </p>
          )}
        </div>

        <Button
          type="submit"
          disabled={isSubmitting}
          className="h-14 w-full rounded-2xl cursor-pointer text-white"
        >
          {isSubmitting ? "Creating Account..." : "Create Account"}
        </Button>
      </form>

      <p className="mt-8 text-center text-sm text-muted-foreground">
        Already have an account?{" "}
        <Link
          href="/login"
          className="font-semibold text-primary hover:underline"
        >
          Login
        </Link>
      </p>
    </>
  );
}
