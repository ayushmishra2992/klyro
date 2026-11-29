"use client";

import { useEffect, useState } from "react";

export default function InterviewTimer() {
  const [seconds, setSeconds] = useState(0);

  useEffect(() => {
    const interval = setInterval(() => setSeconds((prev) => prev + 1), 1000);
    return () => clearInterval(interval);
  }, []);

  const mins = String(Math.floor(seconds / 60)).padStart(2, "0");
  const secs = String(seconds % 60).padStart(2, "0");

  return (
    <div className="text-right">
      <p className="text-xs text-muted-foreground">Elapsed</p>
      <p className="font-mono text-lg font-semibold tabular-nums" aria-label={`${mins} minutes ${secs} seconds elapsed`}>
        {mins}:{secs}
      </p>
    </div>
  );
}
