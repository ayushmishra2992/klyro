"use client";

import { useEffect, useState } from "react";

export default function InterviewTimer() {
  const [seconds, setSeconds] = useState(0);

  useEffect(() => {
    const interval = setInterval(() => {
      setSeconds((prev) => prev + 1);
    }, 1000);

    return () => clearInterval(interval);
  }, []);

  const hrs = String(Math.floor(seconds / 3600)).padStart(2, "0");
  const mins = String(Math.floor((seconds % 3600) / 60)).padStart(2, "0");
  const secs = String(seconds % 60).padStart(2, "0");

  return (
    <div className="rounded-xl px-2  w-26  ">

      <p className="text-xs text-muted-foreground">
        Elapsed Time
      </p>

      <p className="text-xl  font-bold">
        {hrs}:{mins}:{secs}
      </p>

    </div>
  );
}