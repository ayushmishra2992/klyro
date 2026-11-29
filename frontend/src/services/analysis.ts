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
  const response = await api.post(`/job/analyze/${jobId}`);
  return response.data;
};

/** Run skill-gap analysis. The user comes from the JWT. */
export const analyzeSkillGap = async (jobId: string, resumeId?: string) => {
  const response = await api.post(`/job/skill-gap/${jobId}`, null, {
    params: resumeId ? { resume_id: resumeId } : undefined,
  });
  return response.data;
};

/** Latest stored skill-gap analysis for a job, or null if none exists. */
export const getSkillGap = async (jobId: string) => {
  try {
    const response = await api.get(`/job/skill-gap/${jobId}`);
    return response.data;
  } catch (error: unknown) {
    if ((error as { response?: { status?: number } })?.response?.status === 404) {
      return null;
    }
    throw error;
  }
};
