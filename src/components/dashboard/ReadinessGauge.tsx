"use client";

import GaugeComponent from "react-gauge-component";

interface Props {
  value?: number;
}

export default function ReadinessGauge({ value = 0 }: Props) {
  
  return (
    <div className="rounded-2xl border border-border bg-card p-6">
      <h2 className="mb-3 text-lg text-center font-semibold">Hiring Readiness</h2>

      <GaugeComponent type="semicircle" value={value} />
    </div>
  );
}
