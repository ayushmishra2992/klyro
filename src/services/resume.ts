import api from "@/lib/axios";

export const uploadResume = async (file: File) => {
  const formData = new FormData();

  formData.append("file", file);

  const response = await api.post(
    "/resume/upload",
    formData,
    {
      headers: {
        "Content-Type": "multipart/form-data",
      },
    },
  );

  return response.data;
};

export const getMyResume = async () => {
  const response = await api.get("/resume/my-resume");

  return response.data;
};
export interface ResumeFileLink {
  url: string;
  /** Unix seconds; null for legacy public files. */
  expires_at: number | null;
  private: boolean;
}

/** Short-lived link to the signed-in user's resume (requested on demand, never stored). */
export const getResumeFile = async (): Promise<ResumeFileLink> => {
  const response = await api.get("/resume/file");
  return response.data;
};
