export type InterviewStatus = "created" | "in_progress" | "completed";

export interface InterviewPreview {
  interview_id: string;
  interview_title: string;
  difficulty: string;
  total_questions: number;
  estimated_duration: number;
  categories: string[];
  instructions: string[];
  status: InterviewStatus | string;
  mode?: InterviewMode;
}

export interface InterviewHistoryItem {
  interview_id: string;
  job_id?: string | null;
  /** M8.4 background report: "pending" | "running" | "ready" | "failed" (null if none). */
  report_status?: "pending" | "running" | "ready" | "failed" | null;
  title: string;
  difficulty: string;
  score: number | null;
  status: InterviewStatus | string;
  questions: number;
  duration: number;
  categories: string[];
  instructions: string[];
  created_at: string | null;
  mode?: InterviewMode;
}

export interface SkillGapRecommendations {
  learning_roadmap: string[];
  priority: string[];
  project_suggestions: string[];
  courses: string[];
}

export interface SkillGap {
  match_score: number;
  matched_skills: string[];
  missing_skills: string[];
  extra_skills: string[];
  recommendations?: SkillGapRecommendations;
}

export type InterviewMode = "friendly" | "technical" | "senior" | "pressure";
export type InterviewFocus = "general" | "projects";

export const INTERVIEW_MODES: { value: InterviewMode; label: string; description: string }[] = [
  { value: "friendly", label: "Friendly", description: "Warm and encouraging. Good for a first run." },
  { value: "technical", label: "Technical", description: "Neutral and precise. The standard interview." },
  { value: "senior", label: "Senior Engineer", description: "Probes reasoning, trade-offs and failure modes." },
  { value: "pressure", label: "Pressure", description: "Brisk and challenging, but always respectful." },
];

export interface ProjectClaimSummary {
  project: string;
  claim: string;
  category?: string;
  source: "resume";
  status: "unverified" | "discussed" | "confirmed" | "needs_clarification";
  evidence: { text: string; source: "candidate_confirmed"; question_number: number }[];
  assessment: { label: string; source: "ai_inference"; question_number: number } | null;
}

export interface InterviewQuestion {
  question_number: number;
  skill: string;
  difficulty: string;
  question: string;
  kind?: "next_topic" | "follow_up" | "project_defense" | null;
  rationale?: string | null;
  topic?: string | null;
}

export interface Rubric {
  correctness?: number;
  completeness?: number;
  reasoning?: number;
  examples?: number;
  tradeoffs?: number;
  situation?: number;
  task?: number;
  action?: number;
  result?: number;
}

export interface CommunicationFeedback {
  structure: "clear" | "partially_clear" | "unstructured";
  main_point: "early" | "late" | "never";
  addressed_question: "fully" | "partially" | "no";
  notes: string[];
  tips: string[];
}

export interface CommunicationMetrics {
  approximate: boolean;
  mode: "voice" | "typed" | "unknown";
  word_count: number;
  duration_seconds: number | null;
  time_to_first_word_seconds: number | null;
  words_per_minute: number | null;
  long_pauses: number;
  longest_pause_seconds: number | null;
  fillers: Record<string, number>;
  filler_count: number;
  filler_count_is_lower_bound: boolean;
  length: "short" | "ok" | "long" | null;
}

export interface CommunicationSummary {
  answers: number;
  voice_answers: number;
  average_wpm: number | null;
  long_pauses: number;
  filler_count: number;
  answers_too_long: number;
  answers_too_short: number;
  main_point_late: number;
  approximate: boolean;
}

export interface Evaluation {
  question_number?: number;
  score: number;
  strengths: string[];
  missing_points: string[];
  feedback: string;
  ideal_answer: string;
  // Evaluation v2 (absent on legacy interviews)
  version?: number;
  question_type?: "technical" | "behavioral";
  score_explanation?: string;
  weak_reasoning?: string[];
  rubric?: Rubric;
  improved_answer?: string;
  concepts_to_learn?: string[];
  revision_topics?: string[];
  communication?: CommunicationFeedback | null;
  communication_metrics?: CommunicationMetrics | null;
}

export interface ReportQuestion {
  question_number: number;
  skill: string;
  question: string;
  answer: string | null;
  answer_meta?: import("@/lib/answerTiming").AnswerMeta | null;
  kind?: string;
  rationale?: string | null;
  evaluation: Evaluation | null;
}

export interface SkillScore {
  name: string;
  score: number;
}

export interface InterviewReport {
  overall_score: number;
  overall_rating: string;
  strengths: string[];
  improvement_areas: string[];
  hiring_recommendation: string;
  final_feedback: string;
  total_questions: number;
  duration: number;
  skill_scores: SkillScore[];
  questions?: ReportQuestion[];
  mode?: InterviewMode;
  project_claims?: ProjectClaimSummary[];
  communication_summary?: CommunicationSummary | null;
}
