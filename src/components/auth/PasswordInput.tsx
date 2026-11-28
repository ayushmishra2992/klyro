"use client";

import { Eye, EyeOff } from "lucide-react";
import { useState } from "react";
import type { FieldError, UseFormRegister } from "react-hook-form";

interface PasswordInputProps {
  register: UseFormRegister<{ password: string }>;
  error?: FieldError;
}

export default function PasswordInput({ register, error }: PasswordInputProps) {
  const [show, setShow] = useState(false);

  return (
    <div className="relative">
      <input
        {...register("password")}
        type={show ? "text" : "password"}
        placeholder="Password"
        className="
w-full
rounded-2xl
border
border-border
bg-background
px-5
py-4
text-foreground
placeholder:text-muted-foreground
outline-none
transition
focus:border-primary
focus:ring-2
focus:ring-primary/20
"
      />

      <button
        type="button"
        onClick={() => setShow(!show)}
        className="absolute right-4 top-5"
      >
        {show ? <EyeOff size={18} /> : <Eye size={18} />}
      </button>

      {error && <p className="mt-1 text-sm text-red-400">{error.message}</p>}
    </div>
  );
}
