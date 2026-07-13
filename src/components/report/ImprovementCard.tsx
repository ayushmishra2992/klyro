"use client";

import { CircleAlert } from "lucide-react";

interface Props {
  improvements: string[];
}

export default function ImprovementCard({ improvements }: Props) {
  return (
    <div className="rounded-3xl border border-border bg-card p-8 shadow-sm">
      <h2 className="mb-8 text-2xl font-semibold">Areas for Improvement</h2>

      <div className="space-y-5">
        {improvements.map((item) => (
          <div key={item} className="flex items-start gap-4">
            <CircleAlert className="mt-1 h-6 w-6 text-red-500" />

            <p className="leading-7">{item}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
