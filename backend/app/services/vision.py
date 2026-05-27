"""
Claude Vision wrapper.

Behavior:
  - If ANTHROPIC_API_KEY is set, call the real Claude Vision API with the
    system prompt at app/prompts/facial_analyst.md and parse the JSON
    response into the Analysis pydantic model.
  - If the key is missing OR the call fails for any reason (network error,
    API error, malformed JSON), log it and fall back to a neutral stub
    Analysis so the rest of the pipeline (DB, trend detection, frontend)
    can still be exercised.

This dual-mode is deliberate: it means a developer / grader without an
API key can still run the demo end-to-end, and our backend never returns
an opaque 500 to the frontend just because Anthropic had a hiccup.
"""
from __future__ import annotations

import base64
import json
import logging
import re
from functools import lru_cache
from pathlib import Path

from app.config import settings
from app.models.schemas import Analysis, Recommendation, Signal
from app.utils.image import preprocess

logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "facial_analyst.md"

_BASE_USER_INSTRUCTION = (
    "Analyze the attached selfie and respond with ONLY a JSON object that "
    "matches the Analysis schema described in the system prompt. Do not "
    "wrap the JSON in markdown code fences. Do not add commentary."
)

# Appended when the client asks for a Chinese response. The closed-vocabulary
# `label` slugs and all enum values (region / severity / priority) stay in
# English on purpose: the backend tracks signal recurrence by slug, so
# translating them would break trend detection. Only the human-readable free
# text changes language.
_ZH_LANGUAGE_INSTRUCTION = (
    " Write the human-readable free-text fields — every `note`, the "
    "`reasoning`, and each recommendation's `action` — in Simplified Chinese "
    "(简体中文). Keep every `label` as the exact English closed-vocabulary "
    "slug, and keep every `region`, `severity`, and `priority` value as the "
    "exact English enum string from the schema. If `reasoning` must start "
    "with the CANNOT_ASSESS: marker, keep that marker in English."
)


# Appended when the user has indicated they are wearing makeup. Makeup hides
# and fakes biomarkers and cannot be reversed, so we tell the model to stay
# conservative rather than read a masked region as healthy.
_MAKEUP_INSTRUCTION = (
    " The user has indicated they are wearing makeup today. Follow the "
    "'Expression and makeup' section of the system prompt: treat foundation, "
    "concealer, blush, bronzer/contour and lip color as confounders that may "
    "hide signals; do not report a masked signal as reassuringly absent; "
    "prefer lower severity and a more conservative score; and state clearly "
    "in the reasoning that makeup may be masking signals and the result is "
    "less certain."
)


def _user_instruction(lang: str, makeup: bool = False) -> str:
    """Build the per-request user instruction, language- and makeup-aware."""
    parts = [_BASE_USER_INSTRUCTION]
    if lang == "zh":
        parts.append(_ZH_LANGUAGE_INSTRUCTION)
    if makeup:
        parts.append(_MAKEUP_INSTRUCTION)
    return "".join(parts)


@lru_cache(maxsize=1)
def _load_system_prompt() -> str:
    """Read the facial-analyst system prompt once and cache it.

    Cached because the prompt is identical across requests and re-reading
    from disk per call is wasted I/O.
    """
    try:
        return PROMPT_PATH.read_text(encoding="utf-8")
    except FileNotFoundError:
        logger.warning("System prompt missing at %s; using empty fallback.", PROMPT_PATH)
        return ""


async def analyze_image(
    image_bytes: bytes, lang: str = "en", makeup: bool = False
) -> Analysis:
    """Run vision analysis on a raw uploaded image.

    `lang` ('en' or 'zh') selects the language of the human-readable output
    (note / reasoning / recommendation text). Signal slugs and enum values
    are always English regardless of `lang`.

    `makeup` is the user's self-declaration that they are wearing makeup;
    when true the model is told to treat cosmetics as confounders and score
    conservatively (see the prompt's 'Expression and makeup' section).

    Always returns a valid Analysis; never raises. On any failure path
    we log and fall back to ``_stub_analysis()``.
    """
    # 1. Preprocess (small failure surface — bad image bytes from client)
    try:
        jpeg_bytes, media_type = preprocess(image_bytes)
    except ValueError as exc:
        logger.warning("Image preprocessing failed: %s — returning stub.", exc)
        return _stub_analysis(reason=f"Could not decode image: {exc}", lang=lang)

    # 2. No API key → stub
    if not settings.anthropic_api_key:
        logger.info("ANTHROPIC_API_KEY not set — returning stub analysis.")
        return _stub_analysis(lang=lang)

    # 3. Real Claude Vision call (with fallback on any error)
    try:
        return await _call_claude(jpeg_bytes, media_type, lang, makeup)
    except _AuthError as exc:
        logger.error("Claude auth failed (%s); check ANTHROPIC_API_KEY.", exc)
        return _stub_analysis(
            reason="Claude auth failed (bad/missing API key).", lang=lang
        )
    except _ParseError as exc:
        logger.error("Claude returned non-JSON or invalid schema: %s", exc)
        return _stub_analysis(
            reason=f"Could not parse model response: {exc}", lang=lang
        )
    except Exception as exc:  # pragma: no cover - exercised via integration
        logger.exception("Claude Vision call failed; falling back to stub.")
        return _stub_analysis(
            reason=f"Claude call failed: {exc.__class__.__name__}", lang=lang
        )


# ---------------- Real call ----------------

class _AuthError(Exception):
    """Raised when the Anthropic API rejects the credentials."""


class _ParseError(Exception):
    """Raised when the model response can't be parsed into Analysis."""


async def _call_claude(
    jpeg_bytes: bytes, media_type: str, lang: str = "en", makeup: bool = False
) -> Analysis:
    """Call Claude Vision with the selfie and return a parsed Analysis.

    Sends the preprocessed JPEG as a base64-encoded image block alongside
    the system prompt at app/prompts/facial_analyst.md, then parses the
    model's JSON response into our Analysis pydantic model.

    temperature=0 so the score is as stable as possible across repeat
    analyses of the same image — we want consistent biomarker scoring,
    not creative variation.
    """
    # Imported lazily so the module still imports cleanly in environments
    # where the SDK isn't installed (e.g. lint-only CI).
    from anthropic import AsyncAnthropic
    from anthropic import APIError, AuthenticationError

    client = AsyncAnthropic(api_key=settings.anthropic_api_key)
    b64 = base64.standard_b64encode(jpeg_bytes).decode("ascii")

    logger.info(
        "Calling Claude Vision: model=%s image_bytes=%d media_type=%s",
        settings.claude_model,
        len(jpeg_bytes),
        media_type,
    )

    try:
        msg = await client.messages.create(
            model=settings.claude_model,
            max_tokens=settings.claude_max_tokens,
            temperature=0.0,
            system=_load_system_prompt(),
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": b64,
                            },
                        },
                        {
                            "type": "text",
                            "text": _user_instruction(lang, makeup),
                        },
                    ],
                }
            ],
        )
    except AuthenticationError as exc:
        raise _AuthError(str(exc)) from exc
    except APIError:
        # Bubble up to the generic Exception handler in analyze_image so
        # network/quota errors aren't mistakenly classified as parse errors.
        raise

    # Log token usage for cost / perf visibility
    usage = getattr(msg, "usage", None)
    if usage is not None:
        logger.info(
            "Claude Vision usage: input_tokens=%s output_tokens=%s stop_reason=%s",
            getattr(usage, "input_tokens", "?"),
            getattr(usage, "output_tokens", "?"),
            getattr(msg, "stop_reason", "?"),
        )

    text = "".join(
        block.text for block in msg.content if getattr(block, "type", "") == "text"
    ).strip()
    if not text:
        raise _ParseError("Empty text response from model.")

    try:
        payload = _extract_json(text)
    except (ValueError, json.JSONDecodeError) as exc:
        raise _ParseError(f"JSON extraction failed: {exc}") from exc

    if not isinstance(payload, dict):
        raise _ParseError(f"Expected JSON object, got {type(payload).__name__}.")

    try:
        return Analysis.model_validate(payload)
    except Exception as exc:  # pydantic.ValidationError, etc.
        raise _ParseError(f"Schema validation failed: {exc}") from exc


def _extract_json(text: str) -> dict:
    """Best-effort JSON extraction from a model response.

    The system prompt asks for raw JSON, but models occasionally wrap it
    in code fences or add a leading sentence. We:
      1. Try a direct json.loads.
      2. Strip ```json ... ``` fences.
      3. Greedily grab the first '{' to the last '}'.
    """
    s = text.strip()
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        pass

    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", s, re.DOTALL)
    if fence_match:
        return json.loads(fence_match.group(1))

    # Greedy fallback: first '{' to last '}'
    start = s.find("{")
    end = s.rfind("}")
    if start != -1 and end != -1 and end > start:
        return json.loads(s[start : end + 1])

    raise ValueError("No JSON object found in model response.")


# ---------------- Stub ----------------

def _stub_analysis(reason: str | None = None, lang: str = "en") -> Analysis:
    """Neutral mid-range response used when the real call is unavailable.

    Localized so a key-less demo still looks right in both languages. The
    signal slug / region / severity / priority stay English, matching a
    real response.
    """
    if lang == "zh":
        note = (
            "占位响应 —— 真实的 Claude Vision 集成尚未启用"
            "（见 services/vision.py）。"
        )
        if reason:
            note = f"{note} 详情：{reason}"
        reasoning = (
            "占位分析。流程已接通，但视觉模型尚未返回结果；此处返回中性的 "
            "5/10，以便下游代码（数据库、趋势检测、界面）仍可运行。"
        )
        action = "继续每日检查。"
    else:
        note = (
            "Stub response — real Claude Vision integration is not active "
            "(see services/vision.py)."
        )
        if reason:
            note = f"{note} Detail: {reason}"
        reasoning = (
            "Stub analysis. The pipeline is wired up but the vision model is "
            "not yet returning results; this returns a neutral 5/10 so "
            "downstream code (DB, trend detection, UI) can be exercised."
        )
        action = "Continue daily check-ins."
    return Analysis(
        score=5.0,
        signals=[
            Signal(
                label="placeholder",
                region="general",
                severity="mild",
                note=note,
            )
        ],
        reasoning=reasoning,
        recommendations=[
            Recommendation(priority="low", action=action),
        ],
    )
