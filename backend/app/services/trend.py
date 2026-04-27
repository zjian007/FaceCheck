"""
Agentic memory layer - trend detection over the user's recent scores.

Two simple rules from the proposal:
  Rule 1 (Threshold):     today's score >= ALERT_SCORE_THRESHOLD  -> alert
  Rule 2 (Rising streak): score has strictly risen for TREND_DAYS days -> warn

Kept deliberately simple in Week 1; can grow into a Bayesian / change-point
detector later without changing the API contract.
"""
from __future__ import annotations

from app.config import settings
from app.models.schemas import Alert


def detect_trend(history: list[dict]) -> Alert:
    """`history` is a list of {date, score, signals} rows, most recent first."""
    if not history:
        return Alert(triggered=False, reason="No history yet.", severity="info")

    latest = history[0]["score"]

    # Rule 1: absolute threshold
    if latest >= settings.alert_score_threshold:
        msg = (
            f"Today's Health Risk Score ({latest:.1f}) crossed the alert "
            f"threshold of {settings.alert_score_threshold:.1f}."
        )
        return Alert(triggered=True, reason=msg, severity="alert")

    # Rule 2: rising-streak trend
    streak_needed = settings.trend_days
    if len(history) >= streak_needed:
        recent_chrono = list(reversed(history[:streak_needed]))
        rising = all(
            recent_chrono[i]["score"] < recent_chrono[i + 1]["score"]
            for i in range(streak_needed - 1)
        )
        if rising:
            score_path = " -> ".join(f"{r['score']:.1f}" for r in recent_chrono)
            msg = (
                f"Score has risen for {streak_needed} consecutive days "
                f"({score_path})."
            )
            return Alert(triggered=True, reason=msg, severity="warn")

    return Alert(triggered=False, reason="No alert conditions met.", severity="info")
