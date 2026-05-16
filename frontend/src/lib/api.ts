/**
 * Typed fetch wrapper around the FaceCheck backend.
 *
 * Two deployment modes:
 *  - Dev: VITE_API_BASE_URL is empty, calls go to "/api/..." which Vite
 *    proxies to http://127.0.0.1:8000 (see vite.config.ts).
 *  - Prod: set VITE_API_BASE_URL to the absolute backend URL.
 */
import type {
  AnalyzeResponse,
  DisclaimerResponse,
  HealthResponse,
  HistoryResponse,
} from "./types";

const RAW_BASE = (import.meta.env.VITE_API_BASE_URL ?? "").trim();
const BASE = RAW_BASE || "/api";

class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: {
      Accept: "application/json",
      ...(init?.headers ?? {}),
    },
  });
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

export const api = {
  health: () => request<HealthResponse>("/health"),

  disclaimer: () => request<DisclaimerResponse>("/disclaimer"),

  analyze: (photo: Blob) => {
    const fd = new FormData();
    // The filename matters less than the content-type; backend checks the
    // latter. We pick .jpg unless the blob already declares its type.
    const ext = photo.type === "image/png" ? "png" : "jpg";
    fd.append("photo", photo, `selfie.${ext}`);
    return request<AnalyzeResponse>("/analyze", {
      method: "POST",
      body: fd,
    });
  },

  history: (days = 30) =>
    request<HistoryResponse>(`/history?days=${encodeURIComponent(days)}`),
};

export { ApiError };
