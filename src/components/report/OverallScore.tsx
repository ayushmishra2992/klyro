"use client";

import { Trophy } from "lucide-react";
import { useEffect, useState } from "react";

interface Props {
  score: number;
}

export default function OverallScore({ score }: Props) {
  const [displayScore, setDisplayScore] = useState(0);

  useEffect(() => {
    let current = 0;

    const interval = setInterval(() => {
      current++;

      setDisplayScore(current);

      if (current >= score) {
        clearInterval(interval);
      }
    }, 20);

    return () => clearInterval(interval);
  }, [score]);

  return (
    <div className="rounded-3xl border border-border bg-card p-8 shadow-sm">
      <div className="flex items-center gap-4">
        <div className="rounded-2xl bg-yellow-500/10 p-4">
          <Trophy className="h-8 w-8 text-yellow-500" />
        </div>

        <div>
          <h2 className="text-2xl font-semibold">Overall Score</h2>

          <p className="text-muted-foreground">AI Interview Performance</p>
        </div>
      </div>

      <div className="mt-10 flex justify-center">
        <div className="relative flex h-56 w-56 items-center justify-center rounded-full border-10 border-primary">
          <span className="text-6xl font-bold">{displayScore}</span>

          <span className="absolute bottom-12 text-muted-foreground">/100</span>
        </div>
      </div>

      <div className="mt-10 h-4 overflow-hidden rounded-full bg-secondary">
        <div
          className="h-full rounded-full bg-primary transition-all duration-1000"
          style={{
            width: `${displayScore}%`,
          }}
        />
      </div>

      <p className="mt-6 text-center text-xl font-medium">
        {score >= 85
          ? "Excellent Performance 🎉"
          : score >= 70
            ? "Good Performance 👍"
            : "Needs Improvement"}
      </p>
    </div>
  );
}
