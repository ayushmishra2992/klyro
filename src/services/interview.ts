import api from "@/lib/axios";
import type { InterviewFocus, InterviewMode } from "@/types/interview";

export interface CreateInterviewOptions {
  mode?: InterviewMode;
  focus?: InterviewFocus;
}

// The user is identified by the JWT; no user id is sent by the client.
export const createInterview = async (jobId: string, options?: CreateInterviewOptions) => {
  const response = await api.post(`/interview/create/${jobId}`, options ?? undefined);
  return response.data;
};

export const startInterview = async (interviewId: string) => {
  const response = await api.post(`/interview/start/${interviewId}`);
  return response.data;
};

export const getMyInterviews = async () => {
  const response = await api.get("/interview/my-interviews");
  return response.data;
};

export const deleteInterview = async (interviewId: string) => {
  const response = await api.delete(`/interview/${interviewId}`);
  return response.data;
};

export const getDashboardStats = async () => {
  const response = await api.get("/interview/stats");
  return response.data;
};
