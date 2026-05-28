"""
Pydantic models defining the contract between Claude Vision, the backend,
and the frontend. The `Analysis` schema is also the JSON shape we ask Claude
to produce (see backend/app/prompts/facial_analyst.md).
"""
from __future__ import annotations

from datetime import date as Date
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


# ---------- Building blocks ----------

Severity = Literal["mild", "moderate", "severe"]


class Signal(BaseModel):
    """A single observed facial signal."""

    label: str = Field(
        ...,
        description=(
            "Short slug for the signal, e.g. 'eye_redness', 'eye_bags', "
            "'pallor', 'sunken_cheeks', 'skin_texture_change'."
        ),
    )
    region: Literal[
        "eyes", "periorbital", "cheeks", "skin", "lips", "forehead", "jaw", "general"
    ] = Field(..., description="Facial region where the signal is observed.")
    severity: Severity = Field(..., description="Mild / moderate / severe.")
    note: str = Field(
        ..., description="One-sentence human-readable description of what was observed."
    )


class Recommendation(BaseModel):
    priority: Literal["low", "medium", "high"]
    action: str = Field(..., description="Concrete action, e.g. 'sleep ≥ 8h tonight'.")


class Analysis(BaseModel):
    """The structured response returned by the AI agent."""

    score: float = Field(..., ge=1.0, le=10.0, description="Health Risk Score 1–10.")
    signals: list[Signal] = Field(default_factory=list)
    reasoning: str = Field(
        ...,
        description=(
            "2–4 sentence explanation of how the score was derived from the signals."
        ),
    )
    recommendations: list[Recommendation] = Field(default_factory=list)
    # ----- Capture-quality detection -----
    # The model also reports whether it saw makeup or a non-neutral expression
    # in the photo. The score is still returned as-is; these flags let the
    # frontend show a "result may be less accurate" caveat banner. Defaults
    # are False so older model responses (without these keys) still validate.
    makeup_detected: bool = Field(
        default=False,
        description=(
            "True when the model sees visible cosmetics in the photo (foundation, "
            "concealer, blush, eye makeup, lipstick, etc.)."
        ),
    )
    smile_detected: bool = Field(
        default=False,
        description=(
            "True when the model sees a non-neutral expression — smile, laugh, "
            "or pronounced squint."
        ),
    )


# ---------- API responses ----------

class HealthResponse(BaseModel):
    status: Literal["ok"]
    model: str
    alert_threshold: float


class Alert(BaseModel):
    triggered: bool
    reason: str = Field(default="")
    severity: Literal["info", "warn", "alert"] = "info"


class AnalyzeResponse(BaseModel):
    analysis: Analysis
    alert: Alert


class HistoryEntry(BaseModel):
    date: Date
    score: float
    signals: list[str] = Field(default_factory=list)


class HistoryResponse(BaseModel):
    entries: list[HistoryEntry]


# ---------- Auth ----------

class RegisterRequest(BaseModel):
    """Sign-up payload. Password length is bounded by bcrypt's 72-byte limit."""

    email: EmailStr
    password: str = Field(
        min_length=8,
        max_length=72,
        description="8-72 characters.",
    )


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class UserPublic(BaseModel):
    """A user as exposed to the client — never includes the password hash."""

    id: int
    email: str


class AuthResponse(BaseModel):
    """Returned by /auth/register and /auth/login."""

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: UserPublic


# ---------- Disclaimer ----------

class DisclaimerResponse(BaseModel):
    """Canonical medical + privacy disclaimer text.

    Fetched by the frontend on app load so a single source of truth (the
    backend) governs what users see. See backend/app/disclaimer.py.
    """

    medical_short: str = Field(..., description="One-sentence medical disclaimer.")
    medical_long: str = Field(..., description="Full medical disclaimer.")
    privacy_short: str = Field(..., description="One-sentence privacy notice.")
    privacy_long: str = Field(..., description="Full privacy notice.")
    version: str = Field(..., description="Policy version (date string).")
