import { cn } from "@/lib/utils";

interface ScoreBarProps {
  label: string;
  value: number;
  max?: number;
  className?: string;
}

/**
 * Horizontal meter for a single score. The value is always printed as text
 * (text tokens, not the bar colour), so the bar is never the only encoding.
 */
export default function ScoreBar({ label, value, max = 10, className }: ScoreBarProps) {
  const pct = Math.max(0, Math.min(100, (value / max) * 100));
  return (
    <div className={cn("space-y-1", className)} title={`${label}: ${value}/${max}`}>
      <div className="flex items-center justify-between text-xs">
        <span className="text-muted-foreground">{label}</span>
        <span className="font-medium tabular-nums text-foreground">
          {value}/{max}
        </span>
      </div>
      <div
        className="h-2 w-full rounded-full bg-secondary"
        role="meter"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={max}
        aria-valuenow={value}
      >
        <div className="h-2 rounded-full" style={{ width: `${pct}%`, background: "var(--chart-1)" }} />
      </div>
    </div>
  );
}
