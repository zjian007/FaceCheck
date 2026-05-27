/**
 * Typed fetch wrapper around the FaceCheck backend.
 *
 * Two deployment modes:
 *  - Dev: VITE_API_BASE_URL is empty, calls go to "/api/..." which Vite
 *    proxies to http://127.0.0.1:8000 (see vite.config.ts).
 *  - Prod: set VITE_API_BASE_URL to the absolute backend URL.
 *
 * Auth: a JWT is attached as `Authorization: Bearer <token>` on every
 * request once `setAuthToken` has been called (the auth context does this).
 * A 401 from any endpoint triggers the registered unauthorized handler so
 * the app can drop the stale token and bounce the user to /login.
 */
import type {
  AnalyzeResponse,
  AuthResponse,
  DisclaimerResponse,
  HealthResponse,
  HistoryResponse,
  UserPublic,
} from "./types";

const RAW_BASE = (import.meta.env.VITE_API_BASE_URL ?? "").trim();
const BASE = RAW_BASE || "/api";

class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

// --- Auth wiring (driven by lib/auth.tsx) ---
let authToken: string | null = null;
let onUnauthorized: (() => void) | null = null;

/** Set (or clear, with null) the bearer token sent on every request. */
export function setAuthToken(token: string | null): void {
  authToken = token;
}

/** Register a callback fired whenever the backend answers 401. */
export function setUnauthorizedHandler(fn: (() => void) | null): void {
  onUnauthorized = fn;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers: Record<string, string> = {
    Accept: "application/json",
    ...((init?.headers as Record<string, string>) ?? {}),
  };
  if (authToken) headers.Authorization = `Bearer ${authToken}`;

  const res = await fetch(`${BASE}${path}`, { ...init, headers });

  if (res.status === 401) {
    // Token missing / expired / invalid — let the app log the user out.
    onUnauthorized?.();
  }

  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      if (body?.detail) detail = String(body.detail);
    } catch {
      /* response was not JSON */
    }
    throw new ApiError(res.status, detail);
  }
  return (await res.json()) as T;
}

/** Build a JSON POST request init. */
function jsonPost(data: unknown): RequestInit {
  return {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  };
}

export const api = {
  // --- meta ---
  health: () => request<HealthResponse>("/health"),

  disclaimer: (lang = "en") =>
    request<DisclaimerResponse>(`/disclaimer?lang=${encodeURIComponent(lang)}`),

  // --- auth ---
  register: (email: string, password: string) =>
    request<AuthResponse>("/auth/register", jsonPost({ email, password })),

  login: (email: string, password: string) =>
    request<AuthResponse>("/auth/login", jsonPost({ email, password })),

  me: () => request<UserPublic>("/auth/me"),

  // --- analysis ---
  /**
   * Submit a selfie for analysis.
   * @param photo      The image blob.
   * @param capturedOn Optional ISO date (YYYY-MM-DD) for backfilling a
   *                   historical photo. Omit for a normal "today" check-in.
   * @param lang       UI language ('en' | 'zh') — the backend writes the
   *                   human-readable analysis text in this language.
   * @param makeup     User self-declaration of wearing makeup; makes the
   *                   model treat cosmetics as confounders and score more
   *                   conservatively.
   */
  analyze: (
    photo: Blob,
    capturedOn?: string,
    lang = "en",
    makeup = false,
  ) => {
    const fd = new FormData();
    // The filename matters less than the content-type; backend checks the
    // latter. We pick .jpg unless the blob already declares its type.
    const ext = photo.type === "image/png" ? "png" : "jpg";
    fd.append("photo", photo, `selfie.${ext}`);
    if (capturedOn) fd.append("captured_on", capturedOn);
    fd.append("lang", lang);
    fd.append("makeup", makeup ? "true" : "false");
    return request<AnalyzeResponse>("/analyze", { method: "POST", body: fd });
  },

  history: (days = 365) =>
    request<HistoryResponse>(`/history?days=${encodeURIComponent(days)}`),
};

export { ApiError };
