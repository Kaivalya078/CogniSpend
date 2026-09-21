"use client";

import {
  createContext,
  useContext,
  useState,
  useEffect,
  useCallback,
  type ReactNode,
} from "react";
import type { UserResponse } from "@/src/lib/types";
import {
  saveTokens,
  clearTokens,
  getAccessToken,
  getUserIdFromToken,
  isTokenExpired,
} from "@/src/lib/auth";
import { loginApi, registerApi, getUser } from "@/src/lib/api";

// ─── Context shape ──────────────────────────────────────────────

interface AuthContextValue {
  user: UserResponse | null;
  userId: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (
    email: string,
    password: string,
    displayName: string,
    currency: string
  ) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

// ─── Provider ───────────────────────────────────────────────────

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserResponse | null>(null);
  const [userId, setUserId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Hydrate auth state from localStorage on mount
  useEffect(() => {
    async function hydrate() {
      try {
        const token = getAccessToken();
        if (!token || isTokenExpired(token)) {
          clearTokens();
          return;
        }
        const uid = getUserIdFromToken(token);
        if (!uid) {
          clearTokens();
          return;
        }
        setUserId(uid);
        const me = await getUser(uid);
        setUser(me);
      } catch {
        clearTokens();
        setUser(null);
        setUserId(null);
      } finally {
        setIsLoading(false);
      }
    }
    hydrate();
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const tokens = await loginApi(email, password);
    saveTokens(tokens.access_token, tokens.refresh_token);

    const uid = getUserIdFromToken(tokens.access_token);
    if (!uid) throw new Error("Invalid token received");
    setUserId(uid);

    const me = await getUser(uid);
    setUser(me);
  }, []);

  const register = useCallback(
    async (
      email: string,
      password: string,
      displayName: string,
      currency: string
    ) => {
      await registerApi({
        email,
        password,
        display_name: displayName,
        currency,
      });
    },
    []
  );

  const logout = useCallback(() => {
    clearTokens();
    setUser(null);
    setUserId(null);
    if (typeof window !== "undefined") window.location.href = "/login";
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        userId,
        isAuthenticated: !!user,
        isLoading,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

// ─── Hook ───────────────────────────────────────────────────────

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return ctx;
}
