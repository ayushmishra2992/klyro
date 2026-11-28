export type SkillTrend = "new" | "improving" | "declining" | "stable";

export interface SkillRecord {
  key: string;
  name: string;
  /** 0-100, recent interviews weighted more. */
  rolling_score: number;
  trend: SkillTrend;
  assessments: number;
  /** Average score (0-100) per interview, oldest first (max 8). */
  history: number[];
  last_assessed_at: string | null;
  recurring_gaps: { concept: string; count: number }[];
  strong: boolean;
  weak: boolean;
  improving: boolean;
  declining: boolean;
  stale: boolean;
  needs_practice: boolean;
}

export interface SkillProfile {
  skills: SkillRecord[];
  interviews_count: number;
  updated_at: string | null;
  summary: {
    strong: string[];
    weak: string[];
    improving: string[];
    declining: string[];
    stale: string[];
    needs_practice: string[];
  };
}

export interface SkillRecommendation {
  skill: string;
  reasons: string[];
  recurring_gaps: string[];
  action: string;
}
