"""Smoke tests for FaceCheck — verify the skeleton + Week 2-3 additions."""
from __future__ import annotations

import io
import asyncio

from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from app.services.trend import detect_trend
from app.services.vision import _extract_json, _stub_analysis, analyze_image
from app.utils.image import preprocess, MAX_SIDE


client = TestClient(app)


# ---- Routes ----

def test_root_returns_metadata() -> None:
    r = client.get("/")
    assert r.status_code == 200
    body = r.json()
    assert body["name"] == "FaceCheck API"


def test_health_endpoint() -> None:
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"


def test_disclaimer_endpoint_serves_canonical_text() -> None:
    """The frontend depends on this shape; treat as a contract test."""
    r = client.get("/disclaimer")
    assert r.status_code == 200
    body = r.json()
    for key in (
        "medical_short",
        "medical_long",
        "privacy_short",
        "privacy_long",
        "version",
    ):
        assert key in body, f"missing field: {key}"
        assert body[key], f"empty field: {key}"
    # The medical disclaimer must be unambiguous about not being a
    # medical device — required for public deployment.
    assert "NOT a medical device" in body["medical_short"]
    # Privacy text must call out that we don't save the image.
    privacy = body["privacy_short"].lower()
    assert "not saved" in privacy or "not stored" in privacy


# ---- Trend ----
# detect_trend is now async (agentic path with deterministic fallback). In the
# test environment ANTHROPIC_API_KEY is unset, so these calls take the
# deterministic fallback — same expected outputs as before.

def test_trend_no_history() -> None:
    assert asyncio.run(detect_trend([])).triggered is False


def test_trend_threshold_alert() -> None:
    a = asyncio.run(detect_trend([{"score": 8.0, "signals": []}]))
    assert a.triggered is True
    assert a.severity == "alert"


def test_trend_rising_streak() -> None:
    history = [
        {"score": 6.0, "signals": []},
        {"score": 5.0, "signals": []},
        {"score": 4.0, "signals": []},
    ]
    a = asyncio.run(detect_trend(history))
    assert a.triggered is True
    assert a.severity == "warn"


# ---- Image preprocessing ----

def _make_png(size: tuple[int, int]) -> bytes:
    img = Image.new("RGB", size, color=(120, 80, 60))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_preprocess_resizes_large_image() -> None:
    big = _make_png((2000, 1000))  # 2000x1000
    out, media = preprocess(big)
    assert media == "image/jpeg"
    out_img = Image.open(io.BytesIO(out))
    w, h = out_img.size
    assert max(w, h) == MAX_SIDE
    # Aspect preserved (2:1 → 512x256)
    assert (w, h) == (512, 256)


def test_preprocess_keeps_small_image_intact_dimensions() -> None:
    small = _make_png((300, 200))
    out, _ = preprocess(small)
    out_img = Image.open(io.BytesIO(out))
    assert out_img.size == (300, 200)


def test_preprocess_rejects_garbage() -> None:
    import pytest
    with pytest.raises(ValueError):
        preprocess(b"definitely not an image")


# ---- Vision JSON extraction ----

def test_extract_json_raw() -> None:
    out = _extract_json('{"score": 5, "signals": [], "reasoning": "ok", "recommendations": []}')
    assert out["score"] == 5


def test_extract_json_fenced() -> None:
    text = 'Here is the analysis:\n```json\n{"score": 6, "ok": true}\n```\nThanks.'
    out = _extract_json(text)
    assert out["score"] == 6


def test_extract_json_greedy() -> None:
    text = 'Sure! {"score": 4, "x": 1} <- here it is'
    out = _extract_json(text)
    assert out["score"] == 4


# ---- Vision fallback (no key configured in test env) ----

def test_analyze_image_falls_back_without_key() -> None:
    img = _make_png((100, 100))
    result = asyncio.run(analyze_image(img))
    # In CI / local test, no real API key is configured; we should get a stub.
    assert 1.0 <= result.score <= 10.0
    assert len(result.signals) >= 1


def test_stub_includes_reason_when_provided() -> None:
    a = _stub_analysis(reason="boom")
    assert "boom" in a.signals[0].note
