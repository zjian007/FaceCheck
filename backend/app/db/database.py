"""
Tiny SQLite layer. We deliberately keep this dependency-free (stdlib only)
so Week 1 stays lightweight; we can swap to SQLAlchemy if scope grows.

Privacy note: we store *scores* and *signal labels* — never the photo itself.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import date as Date
from pathlib import Path
from typing import Iterator

from app.config import settings


SCHEMA = """
CREATE TABLE IF NOT EXISTS daily_score (
    -- one row per (user, day); for MVP there's a single implicit user.
    on_date  TEXT PRIMARY KEY,             -- ISO date 'YYYY-MM-DD'
    score    REAL NOT NULL,
    signals  TEXT NOT NULL,                -- JSON array of signal labels
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_daily_score_date ON daily_score(on_date DESC);
"""


def _db_path() -> Path:
    p = Path(settings.db_path)
    if not p.is_absolute():
        # Resolve relative to backend/ working dir
        p = Path(__file__).resolve().parents[2] / p
    return p


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    path = _db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    """Create tables if they don't exist. Called once on app startup."""
    with connect() as conn:
        conn.executescript(SCHEMA)


def insert_score(on_date: Date, score: float, signals: list[str]) -> None:
    """Upsert today's score. If the user submits multiple times in one day,
    the most recent submission wins (consistent with 'one daily check')."""
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO daily_score (on_date, score, signals)
            VALUES (?, ?, ?)
            ON CONFLICT(on_date) DO UPDATE SET
                score = excluded.score,
                signals = excluded.signals,
                created_at = datetime('now')
            """,
            (on_date.isoformat(), score, json.dumps(signals)),
        )


def get_recent_scores(days: int = 7) -> list[dict]:
    """Return rows for the last `days` days, most recent first."""
    with connect() as conn:
        cur = conn.execute(
            """
            SELECT on_date, score, signals
            FROM daily_score
            WHERE on_date >= date('now', ?)
            ORDER BY on_date DESC
            """,
            (f"-{int(days)} days",),
        )
        out = []
        for row in cur.fetchall():
            out.append(
                {
                    "date": Date.fromisoformat(row["on_date"]),
                    "score": float(row["score"]),
                    "signals": json.loads(row["signals"]),
                }
            )
        return out
