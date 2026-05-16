"""
Agentic memory layer — LLM-driven trend detection with tool use.

When ANTHROPIC_API_KEY is configured, this module runs a real agentic loop:

  1. The agent receives the user's recent daily Health Risk Scores along
     with the signals observed each day.
  2. It can call tools to gather additional context before deciding:
       - get_baseline_stats:    user's mean / stddev / min / max over a window
       - get_signal_frequency:  how often a given signal has appeared lately
  3. Claude returns a structured decision (triggered / severity / reason).

When the API key is missing OR the LLM call fails for any reason (network
error, malformed response, tool-loop overrun) we fall back to the original
deterministic rule set:
    Rule 1 (Threshold):     today's score >= ALERT_SCORE_THRESHOLD  -> alert
    Rule 2 (Rising streak): score has strictly risen for TREND_DAYS days -> warn

This dual-mode mirrors `services/vision.py`: the demo, the tests, and any
grader without an API key all still work end-to-end.
"""
from __future__ import annotations

import json
import logging
import statistics
from collections import Counter

from app.config import settings
from app.db.database import get_recent_scores
from app.models.schemas import Alert

logger = logging.getLogger(__name__)


# ============================================================
# Public entry point
# ============================================================

async def detect_trend(history: list[dict]) -> Alert:
    """Decide whether to raise an alert.

    `history` is a list of {date, score, signals} rows, MOST RECENT FIRST.
    Returns a valid Alert; never raises. If the agentic path fails for any
    reason it falls back to the deterministic rules.
    """
    if not history:
        return Alert(triggered=False, reason="No history yet.", severity="info")

    # No API key -> deterministic rules (also the path used by the test suite)
    if not settings.anthropic_api_key:
        return _detect_trend_rules(history)

    # Agentic path with deterministic fallback on any error
    try:
        return await _detect_trend_agentic(history)
    except Exception as exc:  # pragma: no cover - exercised via integration
        logger.exception("Agentic trend detection failed; falling back: %s", exc)
        rule_decision = _detect_trend_rules(history)
        rule_decision.reason = f"[agentic fallback] {rule_decision.reason}"
        return rule_decision


# ============================================================
# Agentic path — Claude with tool use
# ============================================================

_AGENTIC_SYSTEM_PROMPT = """You are FaceCheck's trend analyst.

You receive a user's recent daily Health Risk Scores (1.0 = healthy, 10.0 =
very concerning) along with the facial signals observed each day. Your job
is to decide whether to raise an alert and at what severity.

Severity levels:
  - "info":  No action needed; trend looks normal or noisy in a benign way.
  - "warn":  Concerning pattern worth user attention but not urgent.
  - "alert": Strong concern; user should consider seeking medical advice.

Reasoning principles:
  - Bias toward "info" when data is sparse or looks like noise.
  - Escalate to "warn" for sustained directional trajectories or unusual
    repeating signal patterns.
  - Reserve "alert" for clearly severe scores, sharp accelerations, or
    obvious red-flag signal combinations.
  - Trajectories matter more than single-day spikes. A clearly recovering
    trajectory can override a high single-day score.

You may call the available tools (get_baseline_stats, get_signal_frequency)
to gather more context before deciding. Use them when they would change
your decision; skip them when the answer is clear from the history alone.

When you are ready, output ONLY a JSON object (no markdown fences, no prose
before or after) of exactly this shape:
  {
    "triggered": true | false,
    "severity":  "info" | "warn" | "alert",
    "reason":    "one or two sentences explaining the decision"
  }
"""


_TOOLS = [
    {
        "name": "get_baseline_stats",
        "description": (
            "Return the user's score baseline: mean, stddev, min, and max over "
            "the last N days. Useful for judging how today's score compares to "
            "the user's normal."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "window_days": {
                    "type": "integer",
                    "description": "Window size in days (default 30, max 90).",
                },
            },
        },
    },
    {
        "name": "get_signal_frequency",
        "description": (
            "Return how many days a given signal label has been observed in "
            "the last N days. Useful for distinguishing chronic from new "
            "signals (e.g. eye_redness every day vs. a single occurrence)."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "signal_label": {
                    "type": "string",
                    "description": "The signal slug, e.g. 'eye_redness'.",
                },
                "window_days": {
                    "type": "integer",
                    "description": "Window size in days (default 14).",
                },
            },
            "required": ["signal_label"],
        },
    },
]


async def _detect_trend_agentic(history: list[dict]) -> Alert:
    """Run the agentic loop: prompt -> (tool calls)* -> structured decision."""
    # Lazy import so test envs without the SDK don't choke when we never reach this path.
    from anthropic import AsyncAnthropic

    client = AsyncAnthropic(api_key=settings.anthropic_api_key)

    user_msg = _format_history_message(history)
    messages: list[dict] = [{"role": "user", "content": user_msg}]
    max_turns = 4  # plenty for 0-2 tool calls before the final decision

    for _ in range(max_turns):
        resp = await client.messages.create(
            model=settings.claude_model,
            max_tokens=settings.claude_max_tokens,
            system=_AGENTIC_SYSTEM_PROMPT,
            tools=_TOOLS,
            messages=messages,
        )

        if resp.stop_reason == "tool_use":
            tool_results = []
            for block in resp.content:
                if block.type == "tool_use":
                    result = _run_tool(block.name, dict(block.input or {}))
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": json.dumps(result),
                        }
                    )
            messages.append({"role": "assistant", "content": resp.content})
            messages.append({"role": "user", "content": tool_results})
            continue

        # end_turn (or max_tokens) -> read text content as the final JSON decision
        text_blocks = [b.text for b in resp.content if b.type == "text"]
        if not text_blocks:
            raise RuntimeError("Agent returned no text content for final decision.")
        decision = _parse_decision("\n".join(text_blocks))
        return Alert(**decision)

    raise RuntimeError(f"Agent exceeded {max_turns} turns without a decision.")


def _format_history_message(history: list[dict]) -> str:
    """Render the {date,score,signals} rows into a chronological prompt."""
    chrono = list(reversed(history))  # oldest first reads more naturally
    lines = []
    for row in chrono:
        d = row["date"]
        date_str = d.isoformat() if hasattr(d, "isoformat") else str(d)
        sig = ", ".join(row.get("signals", []) or []) or "(no signals)"
        lines.append(f"  {date_str}: score={float(row['score']):.1f}  signals=[{sig}]")
    today = chrono[-1]
    today_signals = ", ".join(today.get("signals", []) or []) or "(no signals)"
    return (
        f"Recent daily readings (oldest -> most recent):\n"
        f"{chr(10).join(lines)}\n\n"
        f"Today's reading: score={float(today['score']):.1f}, "
        f"signals=[{today_signals}].\n"
        f"For reference, the configured absolute-alert threshold is "
        f"{settings.alert_score_threshold:.1f}, but you may override it "
        f"either way based on the trajectory.\n\n"
        f"Decide whether to raise an alert. Use the tools if useful, then "
        f"output the JSON decision."
    )


# ============================================================
# Tool implementations (sync — they hit the local SQLite DB)
# ============================================================

def _run_tool(name: str, args: dict) -> dict:
    if name == "get_baseline_stats":
        return _tool_baseline(int(args.get("window_days", 30)))
    if name == "get_signal_frequency":
        return _tool_signal_frequency(
            str(args["signal_label"]),
            int(args.get("window_days", 14)),
        )
    return {"error": f"unknown tool: {name}"}


def _tool_baseline(window_days: int) -> dict:
    window_days = max(1, min(window_days, 90))
    rows = get_recent_scores(days=window_days)
    scores = [float(r["score"]) for r in rows]
    if not scores:
        return {"window_days": window_days, "n": 0}
    return {
        "window_days": window_days,
        "n": len(scores),
        "mean": round(statistics.fmean(scores), 2),
        "stddev": round(statistics.pstdev(scores), 2) if len(scores) > 1 else 0.0,
        "min": min(scores),
        "max": max(scores),
    }


def _tool_signal_frequency(signal_label: str, window_days: int) -> dict:
    window_days = max(1, min(window_days, 90))
    rows = get_recent_scores(days=window_days)
    counter: Counter[str] = Counter()
    for r in rows:
        for s in r.get("signals", []) or []:
            counter[s] += 1
    return {
        "signal_label": signal_label,
        "window_days": window_days,
        "days_seen": counter.get(signal_label, 0),
        "total_days_with_data": len(rows),
    }


# ============================================================
# Final-decision JSON parsing
# ============================================================

def _parse_decision(text: str) -> dict:
    """Robust extractor for the agent's final JSON. Tolerates code fences."""
    text = text.strip()

    # Strip ```json ... ``` fences if present
    if text.startswith("```"):
        text = text[3:]
        first_nl = text.find("\n")
        if first_nl != -1:
            text = text[first_nl + 1 :]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()

    # Greedy: take the first balanced { ... } block
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise RuntimeError(f"No JSON object found in agent response: {text!r}")
    obj = json.loads(text[start : end + 1])

    triggered = bool(obj.get("triggered", False))
    severity = obj.get("severity", "info")
    if severity not in ("info", "warn", "alert"):
        severity = "warn" if triggered else "info"
    reason = str(obj.get("reason", "")).strip()
    return {"triggered": triggered, "severity": severity, "reason": reason}


# ============================================================
# Deterministic fallback (preserves Week 1 behavior)
# ============================================================

def _detect_trend_rules(history: list[dict]) -> Alert:
    """Original rule-based detection. Used in tests and on agentic failure."""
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
