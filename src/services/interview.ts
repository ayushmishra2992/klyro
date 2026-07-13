import api from "@/lib/axios";

export const createInterview = async (jobId: string, userId: string) => {
  const response = await api.post(`/interview/create/${jobId}`, null, {
    params: {
      user_id: userId,
    },
  });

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

export const deleteInterview = async (
  interviewId: string,
) => {
  const response = await api.delete(
    `/interview/${interviewId}`,
  );

  return response.data;
};

export const getDashboardStats = async () => {
  const response = await api.get("/interview/stats");

  return response.data;
};