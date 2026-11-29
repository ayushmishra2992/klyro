/** Score helpers shared by history, profile and dashboard views. */

export interface Scored {
  score?: number | null;
}

/** Scores of completed interviews only (in-progress ones have no score). */
export function completedScores(items: Scored[]): number[] {
  return items
    .map((item) => item.score)
    .filter((s): s is number => typeof s === "number" && Number.isFinite(s));
}

export function averageScore(items: Scored[]): number {
  const scores = completedScores(items);
  if (!scores.length) return 0;
  return Math.round(scores.reduce((sum, s) => sum + s, 0) / scores.length);
}

export function bestScore(items: Scored[]): number {
  const scores = completedScores(items);
  return scores.length ? Math.round(Math.max(...scores)) : 0;
}
