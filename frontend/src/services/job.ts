import api from "@/lib/axios";

export interface JobRequest {
  title: string;
  company: string;
  jd_text: string;
}

export const uploadJobDescription = async (
  data: JobRequest
) => {
  const response = await api.post(
    "/job/upload",
    data
  );

  return response.data;
};

export const getMyJobs = async () => {
  const response = await api.get("/job/my-jobs");

  return response.data;
};