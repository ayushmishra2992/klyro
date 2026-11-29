"use client";

import clsx from "clsx";

import { LogoMark } from "@/components/brand/Logo";

interface Props {
  speaking: boolean;
  listening: boolean;
  label?: string;
}

/** The Klyro interviewer: the brand mark with a state ring. */
export default function Avatar({ speaking, listening, label = "Klyro" }: Props) {
  const status = speaking ? "Speaking" : listening ? "Listening" : "Waiting";

  return (
    <div className="flex flex-col items-center" aria-live="polite">
      <div className="relative flex h-24 w-24 items-center justify-center">
        <div
          className={clsx(
            "absolute inset-0 rounded-full transition-colors duration-500",
            speaking ? "animate-pulse bg-primary/25" : listening ? "animate-pulse bg-success/20" : "bg-primary/10",
          )}
          aria-hidden
        />
        <div
          className={clsx(
            "absolute inset-2 rounded-full border-2 transition-colors duration-500",
            speaking ? "border-primary" : listening ? "border-success" : "border-border",
          )}
          aria-hidden
        />
        <LogoMark className="relative h-12 w-12" />
      </div>

      <p className="mt-2 text-sm font-semibold">{label}</p>
      <span
        className={clsx(
          "mt-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium",
          speaking && "bg-primary/15 text-brand",
          listening && "bg-success/15 text-success",
          !speaking && !listening && "bg-secondary text-muted-foreground",
        )}
      >
        {status}
      </span>
    </div>
  );
}
