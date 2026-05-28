/**
 * Mirrors backend/app/models/schemas.py
 *
 * Keep these in sync by hand for now. When the backend stabilizes (Week 7+)
 * we can codegen from /openapi.json instead.
 */

export type Severity = "mild" | "moderate" | "severe";
export type AlertSeverity = "info" | "warn" | "alert";
export type Priority = "low" | "medium" | "high";

export type Region =
  | "eyes"
  | "periorbital"
  | "cheeks"
  | "skin"
  | "lips"
  | "forehead"
  | "jaw"
  | "general";

export interface Signal {
  label: string;
  region: Region;
  severity: Severity;
  note: string;
}

export interface Recommendation {
  priority: Priority;
  action: string;
}

export interface Analysis {
  score: number;
  signals: Signal[];
  reasoning: string;
  recommendations: Recommendation[];
  // AI-side detection — set by the backend so the UI can warn the user
  // that the score is less reliable than usual. Optional for backward
  // compat with older responses.
  makeup_detected?: boolean;
  smile_detected?: boolean;
}

export interface Alert {
  triggered: boolean;
  reason: string;
  severity: AlertSeverity;
}

export interface AnalyzeResponse {
  analysis: Analysis;
  alert: Alert;
}

export interface HistoryEntry {
  date: string; // ISO yyyy-mm-dd
  score: number;
  signals: string[];
}

export interface HistoryResponse {
  entries: HistoryEntry[];
}

export interface HealthResponse {
  status: "ok";
  model: string;
  alert_threshold: number;
}

export interface DisclaimerResponse {
  medical_short: string;
  medical_long: string;
  privacy_short: string;
  privacy_long: string;
  version: string;
}

// ---------- Auth ----------

export interface UserPublic {
  id: number;
  email: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: "bearer";
  user: UserPublic;
}

/**
 * Score zones (mirror of the wireframes color spec).
 */
export function zoneFor(score: number): "green" | "yellow" | "red" {
  if (score <= 4) return "green";
  if (score <= 7) return "yellow";
  return "red";
}
