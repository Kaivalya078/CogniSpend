/**
 * Auth helpers — JWT token management via localStorage.
 */

const ACCESS_TOKEN_KEY = "cognispend_access_token";
const REFRESH_TOKEN_KEY = "cognispend_refresh_token";

// ─── Storage helpers ────────────────────────────────────────────

export function saveTokens(accessToken: string, refreshToken: string): void {
  localStorage.setItem(ACCESS_TOKEN_KEY, accessToken);
  localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
}

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(ACCESS_TOKEN_KEY);
}

export function getRefreshToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(REFRESH_TOKEN_KEY);
}

export function clearTokens(): void {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
}

// ─── JWT decode helpers ─────────────────────────────────────────

interface JwtPayload {
  sub: string;
  exp: number;
  [key: string]: unknown;
}

function decodeJwt(token: string): JwtPayload {
  const base64Url = token.split(".")[1];
  const base64 = base64Url.replace(/-/g, "+").replace(/_/g, "/");
  const jsonPayload = decodeURIComponent(
    atob(base64)
      .split("")
      .map((c) => "%" + ("00" + c.charCodeAt(0).toString(16)).slice(-2))
      .join("")
  );
  return JSON.parse(jsonPayload);
}

export function getUserIdFromToken(token: string): string | null {
  try {
    const payload = decodeJwt(token);
    return payload.sub ?? null;
  } catch {
    return null;
  }
}

export function isTokenExpired(token: string): boolean {
  try {
    const payload = decodeJwt(token);
    if (!payload.exp) return true;
    // Add 10-second buffer so we don't use a token that's about to expire
    return Date.now() >= payload.exp * 1000 - 10_000;
  } catch {
    return true;
  }
}
