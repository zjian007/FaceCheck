"""HTTP routes for FaceCheck."""
from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    status,
)

from app.auth import (
    create_access_token,
    get_current_user,
    get_current_user_optional,
    hash_password,
    verify_password,
)
from app.config import settings
from app.db.database import (
    create_user,
    get_recent_scores,
    get_user_by_email,
    insert_score,
)
from app.disclaimer import get_disclaimer_payload
from app.models.schemas import (
    Alert,
    AnalyzeResponse,
    AuthResponse,
    DisclaimerResponse,
    HealthResponse,
    HistoryEntry,
    HistoryResponse,
    LoginRequest,
    RegisterRequest,
    UserPublic,
)
from app.services.trend import detect_trend
from app.services.vision import analyze_image

router = APIRouter()


# ---------------------------------------------------------------------------
# Meta
# ---------------------------------------------------------------------------

@router.get("/disclaimer", response_model=DisclaimerResponse, tags=["meta"])
def disclaimer(lang: str = "en") -> DisclaimerResponse:
    """Return the canonical medical + privacy disclaimer text.

    The frontend fetches this on app load (and again when the user switches
    language) and displays the short versions in-banner with the long
    versions available behind a 'Details' expand. Single source of truth so
    legal text never drifts between backend, frontend, and docs.

    `lang` selects the language ('en' or 'zh'); unknown values fall back to
    English.
    """
    return DisclaimerResponse(**get_disclaimer_payload(lang))


@router.get("/health", response_model=HealthResponse, tags=["meta"])
def health_check() -> HealthResponse:
    """Liveness probe — used by tests and any future deploy target."""
    return HealthResponse(
        status="ok",
        model=settings.claude_model,
        alert_threshold=settings.alert_score_threshold,
    )


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

@router.post(
    "/auth/register",
    response_model=AuthResponse,
    tags=["auth"],
    status_code=status.HTTP_201_CREATED,
)
def register(body: RegisterRequest) -> AuthResponse:
    """Create an account and return a login token."""
    try:
        user = create_user(
            email=body.email,
            password_hash=hash_password(body.password),
        )
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="That email is already registered.",
        )
    token = create_access_token(user["id"])
    return AuthResponse(
        access_token=token,
        user=UserPublic(id=user["id"], email=user["email"]),
    )


@router.post("/auth/login", response_model=AuthResponse, tags=["auth"])
def login(body: LoginRequest) -> AuthResponse:
    """Verify credentials and return a login token."""
    user = get_user_by_email(body.email)
    if user is None or not verify_password(body.password, user["password_hash"]):
        # Same message for unknown email and wrong password — don't leak
        # which accounts exist.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )
    token = create_access_token(user["id"])
    return AuthResponse(
        access_token=token,
        user=UserPublic(id=user["id"], email=user["email"]),
    )


@router.get("/auth/me", response_model=UserPublic, tags=["auth"])
def me(current_user: Annotated[dict, Depends(get_current_user)]) -> UserPublic:
    """Return the authenticated user. The frontend calls this on app load
    to validate a token saved from a previous session."""
    return UserPublic(id=current_user["id"], email=current_user["email"])


# ---------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------

@router.post(
    "/analyze",
    response_model=AnalyzeResponse,
    tags=["analysis"],
    status_code=status.HTTP_200_OK,
)
async def analyze(
    current_user: Annotated[dict | None, Depends(get_current_user_optional)],
    photo: Annotated[UploadFile, File(description="JPEG/PNG selfie")],
    captured_on: Annotated[
        str | None,
        Form(description="Optional ISO date (YYYY-MM-DD) for backfilling a "
                         "historical photo. Defaults to today."),
    ] = None,
    lang: Annotated[
        str,
        Form(description="Language for human-readable output ('en' or 'zh'). "
                         "Signal slugs and enum values stay English."),
    ] = "en",
    makeup: Annotated[
        bool,
        Form(description="User self-declaration that they are wearing makeup. "
                         "When true the model treats cosmetics as confounders "
                         "and scores more conservatively."),
    ] = False,
) -> AnalyzeResponse:
    """
    Accept a selfie, run facial-biomarker analysis via Claude Vision,
    persist the score under the current user, run trend detection, and
    return the result.

    Guest mode: this endpoint also works with no Authorization header. A
    guest gets a one-off analysis only — nothing is written to the DB and
    trend detection is skipped (there is no per-user history to trend).
    Signing in unlocks saved history and proactive alerts.

    `captured_on` lets a signed-in user backfill an older photo: the score
    is stored against that date instead of today. It is ignored for guests.
    """
    if photo.content_type not in {"image/jpeg", "image/png"}:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported content type: {photo.content_type}",
        )

    # Resolve the date this photo belongs to.
    on_date = date.today()
    is_backfill = False
    if captured_on:
        try:
            on_date = date.fromisoformat(captured_on.strip())
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid capture date {captured_on!r}; expected YYYY-MM-DD.",
            )
        if on_date > date.today():
            raise HTTPException(
                status_code=400,
                detail="Capture date cannot be in the future.",
            )
        is_backfill = on_date != date.today()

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

    # Normalize the requested output language (defensive — defaults to en).
    lang = lang if lang in {"en", "zh"} else "en"

    # 1. Vision analysis — image bytes leave our process only as a base64
    #    payload to Anthropic's API (see services/vision.py).
    analysis = await analyze_image(image_bytes, lang, makeup)

    # 2. Persist + trend — only for signed-in users. A guest gets a one-off
    #    result: nothing is stored, and there is no per-user history to
    #    trend against, so no proactive alert is produced.
    if current_user is None:
        alert = Alert(triggered=False)
    else:
        # Persist — note we extract only the score and signal *labels*,
        # never the image or any image-derived embedding. Scoped to this user.
        insert_score(
            user_id=current_user["id"],
            on_date=on_date,
            score=analysis.score,
            signals=[s.label for s in analysis.signals],
        )

        # Trend / agentic alert (LLM-driven with deterministic fallback).
        # Only meaningful for a "today" check-in — when backfilling an old
        # photo we skip it so the user isn't alerted about a historical date.
        if is_backfill:
            alert = Alert(triggered=False)
        else:
            history = get_recent_scores(
                user_id=current_user["id"], days=settings.rolling_window_days
            )
            alert = await detect_trend(history, lang)

    # Defense in depth: explicitly drop the reference. Python doesn't
    # guarantee immediate memory zeroing, but this makes the intent
    # auditable and frees the buffer for GC before we return.
    del image_bytes

    return AnalyzeResponse(analysis=analysis, alert=alert)


@router.get("/history", response_model=HistoryResponse, tags=["history"])
def history(
    current_user: Annotated[dict, Depends(get_current_user)],
    days: int = 365,
) -> HistoryResponse:
    """Return the current user's Health Risk Scores (most recent first).

    Defaults to a one-year window so backfilled historical entries show up.
    """
    rows = get_recent_scores(user_id=current_user["id"], days=days)
    return HistoryResponse(
        entries=[
            HistoryEntry(date=row["date"], score=row["score"], signals=row["signals"])
            for row in rows
        ]
    )
