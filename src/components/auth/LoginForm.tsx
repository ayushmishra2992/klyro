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
import { useAuth } from "@/providers/AuthProvider";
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
      localStorage.removeItem("resume-analysis");
      localStorage.removeItem("job-analysis");
      localStorage.removeItem("skill-gap");
      localStorage.removeItem("interview-preview");

      localStorage.setItem(STORAGE.ACCESS_TOKEN, response.access_token);

      await refreshUser();
      toast.success("Login successful!");
      router.replace("/dashboard");
    } catch (error: any) {
      const message =
        error?.response?.data?.message ||
        error?.response?.data?.detail?.[0]?.msg ||
        "Something went wrong.";

      toast.error(message);

      console.error(error.response?.data);
    }
  };

  return (
    <>
      <div className="mb-8 text-center">
        <h2 className="text-3xl font-bold">Welcome Back</h2>

        <p className="mt-1 text-muted-foreground">
          Sign in to continue your interview preparation.
        </p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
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
          {isSubmitting ? "Signing In..." : "Login"}
        </Button>
      </form>

      <p className="mt-8 text-center text-sm text-muted-foreground">
        Don't have an account?{" "}
        <Link
          href="/signup"
          className="font-semibold text-primary hover:underline"
        >
          Register
        </Link>
      </p>
    </>
  );
}
