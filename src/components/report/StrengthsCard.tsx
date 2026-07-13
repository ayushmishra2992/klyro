"use client";

import { CheckCircle2 } from "lucide-react";

interface Props {
  strengths: string[];
}

export default function StrengthsCard({ strengths }: Props) {
  return (
    <div className="rounded-3xl border border-border bg-card p-8 shadow-sm">
      <h2 className="mb-8 text-2xl font-semibold">Strengths</h2>

      <div className="space-y-5">
        {strengths.map((item) => (
          <div key={item} className="flex items-start gap-4">
            <CheckCircle2 className="mt-1 h-6 w-6 text-green-500" />

            <p className="leading-7">{item}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
