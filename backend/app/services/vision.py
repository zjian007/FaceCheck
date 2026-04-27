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

import json
import logging
import re
from pathlib import Path

from app.config import settings
from app.models.schemas import Analysis, Recommendation, Signal
from app.utils.image import preprocess

logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "facial_analyst.md"

USER_INSTRUCTION = (
    "Analyze the attached selfie and respond with ONLY a JSON object that "
    "matches the Analysis schema described in the system prompt. Do not "
    "wrap the JSON in markdown code fences. Do not add commentary."
)


def _load_system_prompt() -> str:
    try:
        return PROMPT_PATH.read_text(encoding="utf-8")
    except FileNotFoundError:
        logger.warning("System prompt missing at %s; using empty fallback.", PROMPT_PATH)
        return ""


async def analyze_image(image_bytes: bytes) -> Analysis:
    """Run vision analysis on a raw uploaded image.

    Always returns a valid Analysis; never raises. On any failure path
    we log and fall back to ``_stub_analysis()``.
    """
    # 1. Preprocess (small failure surface — bad image bytes from client)
    try:
        jpeg_bytes, media_type = preprocess(image_bytes)
    except ValueError as exc:
        logger.warning("Image preprocessing failed: %s — returning stub.", exc)
        return _stub_analysis(reason=f"Could not decode image: {exc}")

    # 2. No API key → stub
    if not settings.anthropic_api_key:
        logger.info("ANTHROPIC_API_KEY not set — returning stub analysis.")
        return _stub_analysis()

    # 3. Real Claude Vision call (with fallback on any error)
    try:
        return await _call_claude(jpeg_bytes, media_type)
    except Exception as exc:  # pragma: no cover - exercised via integration
        logger.exception("Claude Vision call failed; falling back to stub: %s", exc)
        return _stub_analysis(reason=f"Claude call failed: {exc.__class__.__name__}")


# ---------------- Real call ----------------

async def _call_claude(jpeg_bytes: bytes, media_type: str) -> Analysis:
    import base64
    from anthropic import AsyncAnthropic

    client = AsyncAnthropic(api_key=settings.anthropic_api_key)
    b64 = base64.standard_b64encode(jpeg_bytes).decode("ascii")

    msg = await client.messages.create(
        model=settings.claude_model,
        max_tokens=settings.claude_max_tokens,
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
                    {"type": "text", "text": USER_INSTRUCTION},
                ],
            }
        ],
    )

    text = "".join(block.text for block in msg.content if getattr(block, "type", "") == "text")
    payload = _extract_json(text)
    return Analysis.model_validate(payload)


def _extract_json(text: str) -> dict:
    """Best-effort JSON extraction.

    The system prompt asks for raw JSON, but models occasionally wrap it
    in code fences or add a leading sentence. We:
      1. Try a direct json.loads.
      2. Strip ```json ... ``` fences.
      3. Greedily grab the first balanced {...} block.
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

def _stub_analysis(reason: str | None = None) -> Analysis:
    """Neutral mid-range response used when the real call is unavailable."""
    note = (
        "Stub response — real Claude Vision integration is not active "
        "(see services/vision.py)."
    )
    if reason:
        note = f"{note} Detail: {reason}"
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
        reasoning=(
            "Stub analysis. The pipeline is wired up but the vision model is "
            "not yet returning results; this returns a neutral 5/10 so "
            "downstream code (DB, trend detection, UI) can be exercised."
        ),
        recommendations=[
            Recommendation(priority="low", action="Continue daily check-ins."),
        ],
    )
