/**
 * Axios-based API client for the CogniSpend backend.
 * All URLs match the actual backend routes exactly.
 */
import axios, { AxiosError, InternalAxiosRequestConfig } from "axios";
import {
  getAccessToken,
  getRefreshToken,
  saveTokens,
  clearTokens,
} from "./auth";
import type {
  TokenResponse,
  RegisterRequest,
  LoginRequest,
  UserResponse,
  FinancialProfileCreate,
  FinancialProfileResponse,
  DecisionRequest,
  DecisionResponse,
  PurchaseItemResponse,
  RecommendationResponse,
  AlertResponse,
  SandboxRequest,
  SandboxResponse,
} from "./types";

// ─── Axios instance ─────────────────────────────────────────────

const api = axios.create({
  baseURL: "http://localhost:8000",
  headers: { "Content-Type": "application/json" },
});

// ─── Request interceptor — attach Bearer token ──────────────────

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = getAccessToken();
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// ─── Response interceptor — handle 401 + token refresh ──────────

let isRefreshing = false;
let failedQueue: Array<{
  resolve: (token: string) => void;
  reject: (err: unknown) => void;
}> = [];

function processQueue(error: unknown, token: string | null = null) {
  failedQueue.forEach((p) => {
    if (error) p.reject(error);
    else p.resolve(token!);
  });
  failedQueue = [];
}

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as InternalAxiosRequestConfig & {
      _retry?: boolean;
    };

    if (error.response?.status !== 401 || originalRequest._retry) {
      return Promise.reject(error);
    }

    // Don't try to refresh auth endpoints themselves
    if (originalRequest.url?.startsWith("/auth/")) {
      return Promise.reject(error);
    }

    const refreshToken = getRefreshToken();
    if (!refreshToken) {
      clearTokens();
      if (typeof window !== "undefined") window.location.href = "/login";
      return Promise.reject(error);
    }

    if (isRefreshing) {
      return new Promise<string>((resolve, reject) => {
        failedQueue.push({ resolve, reject });
      }).then((token) => {
        if (originalRequest.headers) {
          originalRequest.headers.Authorization = `Bearer ${token}`;
        }
        return api(originalRequest);
      });
    }

    originalRequest._retry = true;
    isRefreshing = true;

    try {
      const { data } = await axios.post<TokenResponse>(
        "http://localhost:8000/auth/refresh",
        { refresh_token: refreshToken }
      );
      saveTokens(data.access_token, data.refresh_token);
      processQueue(null, data.access_token);

      if (originalRequest.headers) {
        originalRequest.headers.Authorization = `Bearer ${data.access_token}`;
      }
      return api(originalRequest);
    } catch (refreshError) {
      processQueue(refreshError, null);
      clearTokens();
      if (typeof window !== "undefined") window.location.href = "/login";
      return Promise.reject(refreshError);
    } finally {
      isRefreshing = false;
    }
  }
);

// ─── Auth endpoints (public, no /api/v1 prefix) ────────────────

export async function loginApi(email: string, password: string) {
  const { data } = await api.post<TokenResponse>("/auth/login", {
    email,
    password,
  });
  return data;
}

export async function registerApi(req: RegisterRequest) {
  const { data } = await api.post<UserResponse>("/auth/register", req);
  return data;
}

// ─── User endpoints ─────────────────────────────────────────────

export async function getUser(userId: string) {
  const { data } = await api.get<UserResponse>(
    `/api/v1/users/${userId}`
  );
  return data;
}

// ─── Financial Profile ──────────────────────────────────────────

export async function getCurrentProfile(userId: string) {
  const { data } = await api.get<FinancialProfileResponse>(
    `/api/v1/users/${userId}/financial-profile/current`
  );
  return data;
}

export async function createFinancialProfile(
  userId: string,
  profile: FinancialProfileCreate
) {
  const { data } = await api.post<FinancialProfileResponse>(
    `/api/v1/users/${userId}/financial-profile/`,
    profile
  );
  return data;
}

// ─── Purchase Items ─────────────────────────────────────────────

export async function getPurchaseItems(userId: string) {
  const { data } = await api.get<PurchaseItemResponse[]>(
    `/api/v1/users/${userId}/purchases/`
  );
  return data;
}

// ─── Decision Flow ──────────────────────────────────────────────

export async function evaluatePurchase(userId: string, req: DecisionRequest) {
  const { data } = await api.post<DecisionResponse>(
    `/api/v1/users/${userId}/decide/`,
    req
  );
  return data;
}

// ─── Recommendations ────────────────────────────────────────────

export async function getLatestRecommendations(userId: string) {
  const { data } = await api.get<RecommendationResponse[]>(
    `/api/v1/users/${userId}/recommendations/latest`
  );
  return data;
}

// ─── Alerts ─────────────────────────────────────────────────────

export async function getAlerts(userId: string, unreadOnly = false) {
  const { data } = await api.get<AlertResponse[]>(
    `/api/v1/users/${userId}/alerts/`,
    { params: unreadOnly ? { unread_only: true } : {} }
  );
  return data;
}

export async function getUnreadAlertCount(userId: string) {
  const { data } = await api.get<{ unread_count: number }>(
    `/api/v1/users/${userId}/alerts/unread-count`
  );
  return data.unread_count;
}

export async function markAlertRead(userId: string, alertId: string) {
  const { data } = await api.patch<AlertResponse>(
    `/api/v1/users/${userId}/alerts/${alertId}`,
    { is_read: true }
  );
  return data;
}

export async function markAllAlertsRead(userId: string) {
  const { data } = await api.post<{ marked_read: number }>(
    `/api/v1/users/${userId}/alerts/read-all`
  );
  return data.marked_read;
}

// ─── Sandbox (public, no auth) ──────────────────────────────────

export async function runSandbox(req: SandboxRequest) {
  const { data } = await api.post<SandboxResponse>(
    "/api/v1/sandbox/score",
    req
  );
  return data;
}

export default api;
