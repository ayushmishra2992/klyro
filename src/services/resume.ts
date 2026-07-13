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