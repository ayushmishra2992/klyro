interface SparklineProps {
  /** Values on a fixed 0-100 scale, oldest first. */
  values: number[];
  label: string;
  width?: number;
  height?: number;
}

/**
 * Single-series trend line on a fixed 0-100 scale (no misleading auto-zoom).
 * One series, so no legend: the surrounding row names it. Each point has a
 * native tooltip and a hit target larger than the mark.
 */
export default function Sparkline({ values, label, width = 96, height = 28 }: SparklineProps) {
  if (!values.length) return null;

  const pad = 4;
  const x = (i: number) =>
    values.length === 1 ? width / 2 : pad + (i * (width - pad * 2)) / (values.length - 1);
  const y = (v: number) => pad + ((100 - Math.max(0, Math.min(100, v))) * (height - pad * 2)) / 100;
  const points = values.map((v, i) => `${x(i)},${y(v)}`).join(" ");
  const last = values.length - 1;

  return (
    <svg
      width={width}
      height={height}
      viewBox={`0 0 ${width} ${height}`}
      role="img"
      aria-label={`${label}: ${values.map((v) => Math.round(v)).join(", ")} out of 100 across recent interviews`}
      className="overflow-visible"
    >
      {/* Recessive midline at 50 */}
      <line x1={pad} x2={width - pad} y1={y(50)} y2={y(50)} stroke="var(--border)" strokeWidth={1} strokeDasharray="2 3" />
      {values.length > 1 && (
        <polyline
          points={points}
          fill="none"
          stroke="var(--chart-1)"
          strokeWidth={2}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      )}
      {/* Latest value marker with a surface ring */}
      <circle cx={x(last)} cy={y(values[last])} r={4} fill="var(--chart-1)" stroke="var(--card)" strokeWidth={2} />
      {values.map((v, i) => (
        <circle key={i} cx={x(i)} cy={y(v)} r={8} fill="transparent">
          <title>{`Interview ${i + 1} of ${values.length}: ${Math.round(v)}/100`}</title>
        </circle>
      ))}
    </svg>
  );
}
