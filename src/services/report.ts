import api from "@/lib/axios";
import type { InterviewReport } from "@/types/interview";

/** While the background job runs the API answers 202 with a status. */
export type ReportJobState = { status: "pending" | "running" | "failed"; attempts: number };

export type ReportResult = { ready: true; report: InterviewReport } | { ready: false; state: ReportJobState };

export async function getReport(interviewId: string): Promise<ReportResult> {
  const response = await api.get(`/interview/report/${interviewId}`);
  if (response.status === 202) {
    return { ready: false, state: response.data as ReportJobState };
  }
  return { ready: true, report: response.data as InterviewReport };
}

export async function retryReport(interviewId: string): Promise<void> {
  await api.post(`/interview/${interviewId}/report/retry`);
}

/** Poll delays (ms): 1s, 2s, 4s, then every 10s; give up after ~3 minutes. */
export function nextPollDelay(attempt: number): number {
  return Math.min(1000 * 2 ** attempt, 10000);
}
export const MAX_POLL_MS = 3 * 60 * 1000;
