import api from "@/lib/axios";
import type { SkillProfile, SkillRecommendation } from "@/types/skills";

export const getSkillProfile = async (): Promise<SkillProfile> => {
  const response = await api.get("/skills/profile");
  return response.data;
};

export const getSkillRecommendations = async (): Promise<SkillRecommendation[]> => {
  const response = await api.get("/skills/recommendations");
  return response.data.recommendations;
};
