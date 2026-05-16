"""HTTP routes for FaceCheck."""
from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.config import settings
from app.db.database import get_recent_scores, insert_score
from app.models.schemas import (
    AnalyzeResponse,
    HealthResponse,
    HistoryResponse,
    HistoryEntry,
)
from app.services.trend import detect_trend
from app.services.vision import analyze_image

router = APIRouter()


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

    # 1. Vision analysis (currently a stub — see services/vision.py)
    analysis = await analyze_image(image_bytes)

    # 2. Persist
    insert_score(
        on_date=date.today(),
        score=analysis.score,
        signals=[s.label for s in analysis.signals],
    )

    # 3. Trend / agentic alert (LLM-driven with deterministic fallback)
    history = get_recent_scores(days=settings.rolling_window_days)
    alert = await detect_trend(history)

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
