"use client";

// Fixed bar heights keep rendering pure (no Math.random during render).
const HEIGHTS = [22, 38, 30, 52, 26, 44, 34, 56, 28, 46, 36, 24, 50, 32, 42, 26, 48, 30];

export default function Waveform() {
  return (
    <div className="flex justify-center gap-1" aria-hidden>
      {HEIGHTS.map((height, i) => (
        <span
          key={i}
          className="w-1 animate-pulse rounded-full bg-primary"
          style={{ height: `${height}px`, animationDelay: `${i * 80}ms` }}
        />
      ))}
    </div>
  );
}
