"use client";

export default function Waveform() {
  return (
    <div className="flex justify-center gap-1">
      {[...Array(18)].map((_, i) => (
        <span
          key={i}
          className="w-1 animate-pulse rounded-full bg-primary"
          style={{
            height: `${18 + Math.random() * 40}px`,
            animationDelay: `${i * 80}ms`,
          }}
        />
      ))}
    </div>
  );
}
