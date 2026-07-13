"use client";

import clsx from "clsx";

interface Props {
  speaking: boolean;
  listening: boolean;
}

export default function Avatar({ speaking, listening }: Props) {
  return (
  <div className="flex flex-col items-center">
    {/* Avatar */}

    <div
      className={clsx(
        "relative flex h-25 w-25 items-center justify-center transition-all duration-700",

        speaking && "drop-shadow-[0_0_45px_rgba(59,130,246,.65)]",

        listening && "drop-shadow-[0_0_45px_rgba(34,197,94,.55)]",
      )}
    >
      {/* Outer Ring */}

      <div
        className={clsx(
          "absolute h-20 w-20 rounded-full border transition-all duration-700",

          speaking
            ? "animate-spin border-blue-400"
            : listening
              ? "animate-pulse border-green-400"
              : "border-primary/20",
        )}
      />

      {/* Glow */}

      <div
        className={clsx(
          "absolute h-26 w-26 rounded-full transition-all duration-700",

          speaking
            ? "animate-pulse bg-blue-500/20"
            : listening
              ? "animate-pulse bg-green-500/20"
              : "bg-primary/10",
        )}
      />

      {/* Avatar */}

      <img
        src="/avatar.png"
        alt="NextRound AI"
        className={clsx(
          "relative z-10 h-18 w-18 rounded-full object-cover transition-all duration-500",

          (speaking || listening) && "scale-105",
        )}
      />
    </div>

    <h3 className="mt-2 text-md font-semibold">NextRound AI</h3>

    <div
      className={clsx(
        "mt-2 rounded-full px-3 py-1 text-xs font-medium transition-all",

        speaking && "bg-blue-500/10 text-blue-500",

        listening && "bg-green-500/10 text-green-500",

        !speaking &&
          !listening &&
          "bg-secondary/20 text-muted-foreground",
      )}
    >
      {speaking ? "Speaking" : listening ? "Listening" : "Waiting"}
    </div>
  </div>
);
}
