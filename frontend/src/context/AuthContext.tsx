import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "../api/client";
import { SupportedLanguage, User } from "../types";

interface AuthContextValue {
  user: User | null;
  token: string | null;
  loading: boolean;
  language: SupportedLanguage;
  setLanguage: (lang: SupportedLanguage) => void;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: {
    name: string;
    email: string;
    password: string;
    preferred_language: SupportedLanguage;
    consent_given: boolean;
  }) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(() => localStorage.getItem("sevasetu_token"));
  const [loading, setLoading] = useState<boolean>(true);
  const [language, setLanguageState] = useState<SupportedLanguage>(
    () => (localStorage.getItem("sevasetu_lang") as SupportedLanguage) || "en"
  );

  const setLanguage = useCallback((lang: SupportedLanguage) => {
    setLanguageState(lang);
    localStorage.setItem("sevasetu_lang", lang);
  }, []);

  const refreshUser = useCallback(async () => {
    const stored = localStorage.getItem("sevasetu_token");
    if (!stored) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const res = await api.get<User>("/api/auth/me");
      setUser(res.data);
      if (res.data.preferred_language) {
        setLanguage(res.data.preferred_language);
      }
    } catch {
      localStorage.removeItem("sevasetu_token");
      setToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, [setLanguage]);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const login = async (email: string, password: string) => {
    const res = await api.post("/api/auth/login", { email, password });
    localStorage.setItem("sevasetu_token", res.data.access_token);
    setToken(res.data.access_token);
    setUser(res.data.user);
    if (res.data.user?.preferred_language) {
      setLanguage(res.data.user.preferred_language);
    }
  };

  const register = async (payload: {
    name: string;
    email: string;
    password: string;
    preferred_language: SupportedLanguage;
    consent_given: boolean;
  }) => {
    const res = await api.post("/api/auth/register", payload);
    localStorage.setItem("sevasetu_token", res.data.access_token);
    setToken(res.data.access_token);
    setUser(res.data.user);
    setLanguage(payload.preferred_language);
  };

  const logout = () => {
    localStorage.removeItem("sevasetu_token");
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        language,
        setLanguage,
        login,
        register,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
