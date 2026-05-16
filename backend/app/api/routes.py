"""HTTP routes for FaceCheck."""
from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.config import settings
from app.db.database import get_recent_scores, insert_score
from app.disclaimer import DISCLAIMER_PAYLOAD
from app.models.schemas import (
    AnalyzeResponse,
    DisclaimerResponse,
    HealthResponse,
    HistoryResponse,
    HistoryEntry,
)
from app.services.trend import detect_trend
from app.services.vision import analyze_image

router = APIRouter()


@router.get("/disclaimer", response_model=DisclaimerResponse, tags=["meta"])
def disclaimer() -> DisclaimerResponse:
    """Return the canonical medical + privacy disclaimer text.

    The frontend fetches this once on app load and displays the short
    versions in-banner with the long versions available behind a 'Details'
    expand. Single source of truth so legal text never drifts between
    backend, frontend, and docs.
    """
    return DisclaimerResponse(**DISCLAIMER_PAYLOAD)


@router.get("/health", response_model=HealthResponse, tags=["meta"])
def health_check() -> HealthResponse:
    """Liveness probe — used by tests and any future deploy target."""
    return HealthResponse(
        status="ok",
        model=settings.claude_model,
        alert_threshold=settings.alert_score_threshold,
    )


@router.post(
    "/analyze",
    response_model=AnalyzeResponse,
    tags=["analysis"],
    status_code=status.HTTP_200_OK,
)
async def analyze(
    photo: Annotated[UploadFile, File(description="JPEG/PNG selfie")],
) -> AnalyzeResponse:
    """
    Accept a selfie, run facial-biomarker analysis via Claude Vision,
    persist the score, run trend detection, and return the result.

    NOTE (Week 1): the vision call is a stub. Wire-up happens in Weeks 4–5.
    """
    if photo.content_type not in {"image/jpeg", "image/png"}:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported content type: {photo.content_type}",
        )

    image_bytes = await photo.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Empty file")

    # ----- PRIVACY INVARIANT -----
    # `image_bytes` lives only in this function's local scope. It is:
    #   * preprocessed + sent to Claude Vision over HTTPS (one request),
    #   * never written to disk, never written to the DB,
    #   * never logged (we log content-type and length, not bytes),
    #   * released to GC at the end of this function via `del`.
    # Only the score + signal labels + date are persisted. Any change to
    # this invariant must be reviewed against backend/app/disclaimer.py.
    # -----------------------------

    # 1. Vision analysis — image bytes leave our process only as a base64
    #    payload to Anthropic's API (see services/vision.py).
    analysis = await analyze_image(image_bytes)

    # 2. Persist — note we extract only the score and signal *labels*, never
    #    the image or any image-derived embedding.
    insert_score(
        on_date=date.today(),
        score=analysis.score,
        signals=[s.label for s in analysis.signals],
    )

    # 3. Trend / agentic alert (LLM-driven with deterministic fallback)
    history = get_recent_scores(days=settings.rolling_window_days)
    alert = await detect_trend(history)

    # Defense in depth: explicitly drop the reference. Python doesn't
    # guarantee immediate memory zeroing, but this makes the intent
    # auditable and frees the buffer for GC before we return.
    del image_bytes

    return AnalyzeResponse(analysis=analysis, alert=alert)


@router.get("/history", response_model=HistoryResponse, tags=["history"])
def history(days: int = 30) -> HistoryResponse:
    """Return the user's recent Health Risk Scores (most recent first)."""
    rows = get_recent_scores(days=days)
    return HistoryResponse(
        entries=[
            HistoryEntry(date=row["date"], score=row["score"], signals=row["signals"])
            for row in rows
        ]
    )
