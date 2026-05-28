"""Smoke tests for FaceCheck — verify the skeleton + Week 2-3 additions."""
from __future__ import annotations

import io
import asyncio

from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from app.services.trend import detect_trend
from app.services.vision import (
    _extract_json,
    _stub_analysis,
    _user_instruction,
    analyze_image,
)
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


def test_disclaimer_endpoint_serves_chinese() -> None:
    """?lang=zh returns the Simplified Chinese policy with the same shape."""
    r = client.get("/disclaimer", params={"lang": "zh"})
    assert r.status_code == 200
    body = r.json()
    for key in (
        "medical_short",
        "medical_long",
        "privacy_short",
        "privacy_long",
        "version",
    ):
        assert body.get(key), f"missing/empty field: {key}"
    # Chinese medical text must still flag this is not a medical device.
    assert "医疗设备" in body["medical_short"]
    # Privacy text must still say the image is not saved on our server.
    assert "不会保存" in body["privacy_short"]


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


def test_user_instruction_makeup_flag() -> None:
    """The makeup flag appends conservative-scoring guidance; off by default."""
    plain = _user_instruction("en", makeup=False)
    with_makeup = _user_instruction("en", makeup=True)
    assert "makeup" not in plain.lower()
    assert "makeup" in with_makeup.lower()
    assert len(with_makeup) > len(plain)


def test_analysis_has_detection_fields_default_false() -> None:
    """The schema-level detection flags default to False so older model
    responses (without the keys) still validate, and the stub never
    spuriously triggers the UI caveat banner."""
    a = _stub_analysis()
    assert a.makeup_detected is False
    assert a.smile_detected is False


# ---- Auth ----
# These run against the throwaway SQLite DB set up by tests/conftest.py.

import uuid


def _unique_email() -> str:
    return f"test_{uuid.uuid4().hex[:12]}@example.com"


def _register(password: str = "password123") -> dict:
    """Register a fresh account and return the parsed AuthResponse body."""
    email = _unique_email()
    r = client.post(
        "/auth/register", json={"email": email, "password": password}
    )
    assert r.status_code == 201, r.text
    body = r.json()
    body["_email"] = email
    return body


def test_register_returns_token_and_user() -> None:
    body = _register()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == body["_email"]
    assert isinstance(body["user"]["id"], int)


def test_register_rejects_duplicate_email() -> None:
    email = _unique_email()
    first = client.post(
        "/auth/register", json={"email": email, "password": "password123"}
    )
    assert first.status_code == 201
    dup = client.post(
        "/auth/register", json={"email": email, "password": "password123"}
    )
    assert dup.status_code == 409


def test_register_rejects_short_password() -> None:
    r = client.post(
        "/auth/register", json={"email": _unique_email(), "password": "short"}
    )
    assert r.status_code == 422  # pydantic min_length validation


def test_login_succeeds_with_correct_password() -> None:
    body = _register()
    r = client.post(
        "/auth/login",
        json={"email": body["_email"], "password": "password123"},
    )
    assert r.status_code == 200
    assert r.json()["access_token"]


def test_login_fails_with_wrong_password() -> None:
    body = _register()
    r = client.post(
        "/auth/login",
        json={"email": body["_email"], "password": "wrong-password"},
    )
    assert r.status_code == 401


def test_me_requires_a_token() -> None:
    assert client.get("/auth/me").status_code == 401


def test_me_returns_current_user_with_token() -> None:
    body = _register()
    r = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert r.status_code == 200
    assert r.json()["email"] == body["_email"]


def test_me_rejects_a_garbage_token() -> None:
    r = client.get(
        "/auth/me", headers={"Authorization": "Bearer not-a-real-token"}
    )
    assert r.status_code == 401


# ---- Protected routes ----

def test_history_requires_auth() -> None:
    assert client.get("/history").status_code == 401


def test_history_is_empty_for_a_new_account() -> None:
    body = _register()
    r = client.get(
        "/history",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert r.status_code == 200
    assert r.json()["entries"] == []


def test_analyze_works_as_guest_without_auth() -> None:
    """Guest mode: /analyze works with no token. The result is a one-off —
    not persisted — and carries no proactive alert (no history to trend)."""
    files = {"photo": ("selfie.png", _make_png((100, 100)), "image/png")}
    r = client.post("/analyze", files=files)
    assert r.status_code == 200, r.text
    body = r.json()
    assert 1.0 <= body["analysis"]["score"] <= 10.0
    assert body["alert"]["triggered"] is False


def test_analyze_rejects_a_bad_token() -> None:
    """A token that is present but invalid is still a 401 — a stale token
    must not silently downgrade a signed-in user to guest mode."""
    files = {"photo": ("selfie.png", _make_png((100, 100)), "image/png")}
    r = client.post(
        "/analyze",
        files=files,
        headers={"Authorization": "Bearer not-a-real-token"},
    )
    assert r.status_code == 401


def test_analyze_accepts_lang_param() -> None:
    """/analyze accepts a `lang` form field; 'zh' still returns a valid
    score. (No API key in tests, so this exercises the localized stub.)"""
    files = {"photo": ("selfie.png", _make_png((100, 100)), "image/png")}
    r = client.post("/analyze", files=files, data={"lang": "zh"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert 1.0 <= body["analysis"]["score"] <= 10.0
    assert body["alert"]["triggered"] is False


def test_analyze_accepts_makeup_param() -> None:
    """/analyze accepts a `makeup` form field and still returns a valid
    score. The flag changes the model instruction, not the response shape."""
    files = {"photo": ("selfie.png", _make_png((100, 100)), "image/png")}
    r = client.post("/analyze", files=files, data={"makeup": "true"})
    assert r.status_code == 200, r.text
    assert 1.0 <= r.json()["analysis"]["score"] <= 10.0
