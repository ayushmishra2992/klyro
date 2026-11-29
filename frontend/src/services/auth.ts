import api from "@/lib/axios";
// import { ApiResponse } from "@/types/api";
// import type { User } from "@/types/user";

export interface LoginRequest {
  email: string;
  password: string;
}

export interface SignupRequest {
  name: string;
  email: string;
  password: string;
}

export const login = async (data: LoginRequest) => {
  const response = await api.post(
    "/auth/login",
    data,
  );
  return response.data;
};

export const signup = async (data: SignupRequest) => {
  const response = await api.post(
    "/auth/signup",
    data,
  );

  return response.data;
};

export const getCurrentUser = async () => {
  const response = await api.get("/users/me");
  return response.data;
};

export interface UserProfile {
  name: string;
  email: string;
  created_at: string | null;
}

export const getProfile = async (): Promise<UserProfile> => {
  const response = await api.get("/users/profile");
  return response.data;
};
