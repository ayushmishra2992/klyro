import api from "@/lib/axios";
import type { InterviewFocus, Roadmap } from "@/types/roadmap";

export const getRoadmap = async (jobId: string): Promise<Roadmap> => {
  const response = await api.get(`/roadmap/${jobId}`);
  return response.data;
};

export const refreshRoadmap = async (jobId: string): Promise<Roadmap> => {
  const response = await api.post(`/roadmap/${jobId}/refresh`);
  return response.data;
};

export const updateRoadmapItem = async (
  jobId: string,
  itemId: string,
  status: "todo" | "in_progress" | "done",
): Promise<Roadmap> => {
  const response = await api.patch(`/roadmap/${jobId}/items/${encodeURIComponent(itemId)}`, { status });
  return response.data;
};

export const getInterviewFocus = async (jobId: string): Promise<InterviewFocus> => {
  const response = await api.get(`/roadmap/${jobId}/focus`);
  return response.data;
};
