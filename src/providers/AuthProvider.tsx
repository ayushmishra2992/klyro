"use client";

import {
  createContext,
  useContext,
  useEffect,
  useState,
  ReactNode,
} from "react";
import type { User } from "@/types/user";
import { getCurrentUser } from "@/services/auth";
import { STORAGE } from "@/constants/storage";

interface AuthContextType {
  user: User | null;

  loading: boolean;

  isAuthenticated: boolean;

  refreshUser: () => Promise<void>;

  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);

  const [loading, setLoading] = useState(true);

  const refreshUser = async () => {
    try {
      const currentUser = await getCurrentUser();

      setUser(currentUser);
    } catch {
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  const logout = () => {
    localStorage.removeItem(STORAGE.ACCESS_TOKEN);

    setUser(null);
  };

  useEffect(() => {
    const token = localStorage.getItem(STORAGE.ACCESS_TOKEN);

    if (!token) {
      setLoading(false);

      return;
    }

    refreshUser();
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,

        loading,

        isAuthenticated: !!user,

        refreshUser,

        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider.");
  }

  return context;
}
