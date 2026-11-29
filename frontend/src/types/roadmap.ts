export type RoadmapStatus = "todo" | "in_progress" | "done" | "verified";
export type TopicKind = "skill" | "project" | "concept";

export interface Evidence {
  type: string;
  detail: string;
}

export interface RoadmapItem {
  id: string;
  title: string;
  kind: TopicKind;
  order: number;
  ranked: boolean;
  why: Evidence[];
  activities: string[];
  practice_questions: string[];
  content_source: "ai_generated" | "evidence_only";
  status: RoadmapStatus;
  updated_at: string | null;
}

export interface Roadmap {
  job_id: string;
  role: string | null;
  updated_at: string | null;
  progress: { done: number; total: number };
  next_reassessment: { type: "next_interview"; topics: string[] } | null;
  items: RoadmapItem[];
}

export interface FocusTopic {
  id: string;
  title: string;
  kind: TopicKind;
  why: Evidence[];
  status: RoadmapStatus;
  history: { interview_id: string; question_number: number; question: string; score: number; asked_at: string | null }[];
  practice_questions: { text: string; source: "ai_generated" | "verified" }[];
}

export interface InterviewFocus {
  job_id: string;
  role: string | null;
  topics: FocusTopic[];
}
