import api from "@/lib/axios";

export const analyzeResume = async () => {
  const response = await api.post("/resume/analyze");
  return response.data;
};

export const getResumeAnalysis = async () => {
  const response = await api.get("/resume/analysis");
  return response.data;
};

export const analyzeJob = async (jobId: string) => {
  const response = await api.post(
    `/job/analyze/${jobId}`
  );

  return response.data;
};

export const analyzeSkillGap = async (
  jobId: string,
  resumeId: string,
  userId: string
) => {
  const response = await api.post(
    `/job/skill-gap/${jobId}`,
    null,
    {
      params: {
        resume_id: resumeId,
        user_id: userId,
      },
    }
  );

  return response.data;
};