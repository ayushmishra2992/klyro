import api from "@/lib/axios";

export async function getReport(interviewId: string) {
  const response = await api.get(
    `/interview/report/${interviewId}`,
  );

  return response.data;
}