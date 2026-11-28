import api from "@/lib/axios";
import type { AnswerMeta } from "@/lib/answerTiming";

export const getFirstQuestion = async (interviewId: string) => {
  const response = await api.post(`/interview/next/${interviewId}`);
  return response.data;
};

export const submitResponse = async (
  interviewId: string,
  questionNumber: number,
  answer: string,
  answerMeta?: AnswerMeta,
) => {
  const response = await api.post(`/interview/respond/${interviewId}`, {
    question_number: questionNumber,
    answer,
    // Optional approximate timing; the server ignores it if invalid.
    ...(answerMeta ? { answer_meta: answerMeta } : {}),
  });
  return response.data;
};
