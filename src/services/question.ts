import api from "@/lib/axios";

export const getFirstQuestion = async (interviewId: string) => {
  const response = await api.post(`/interview/next/${interviewId}`);

  return response.data;
};

export const submitResponse = async (
  interviewId: string,
  questionNumber: number,
  answer: string,
) => {
  const response = await api.post(`/interview/respond/${interviewId}`, {
    question_number: questionNumber,
    answer,
  });

  return response.data;
};
