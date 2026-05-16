"""
Database layer for FaceCheck.

Two backends behind one tiny public API (`init_db`, `insert_score`,
`get_recent_scores`):

  - **SQLite** (default, local dev / tests) — stdlib `sqlite3`, no ORM.
  - **PostgreSQL** (production) — chosen automatically when `DATABASE_URL`
    is set (Railway, Render, Heroku-style envs all inject this).

The caller never has to know which engine is behind it. Schema is created
on startup with `CREATE TABLE IF NOT EXISTS`, so deploys are zero-config —
no Alembic / migrations needed for the MVP.

Privacy note: we store *scores* and *signal labels* only — never the photo.
"""
from __future__ import annotations

import json
import logging
import sqlite3
from contextlib import contextmanager
from datetime import date as Date
from pathlib import Path
from typing import Iterator

from app.config import settings

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Backend selection
# ---------------------------------------------------------------------------
# Railway / Render inject DATABASE_URL when a Postgres plugin is attached.
# When it's absent (local dev, CI, tests), we fall back to file-based SQLite.
_PG_PREFIXES = ("postgres://", "postgresql://", "postgresql+psycopg://")


def _use_postgres() -> bool:
    url = (settings.database_url or "").strip()
    return any(url.startswith(p) for p in _PG_PREFIXES)


# ---------------------------------------------------------------------------
# SQLite backend
# ---------------------------------------------------------------------------

_SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS daily_score (
    -- one row per (user, day); for MVP there's a single implicit user.
    on_date    TEXT PRIMARY KEY,             -- ISO date 'YYYY-MM-DD'
    score      REAL NOT NULL,
    signals    TEXT NOT NULL,                -- JSON array of signal labels
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_daily_score_date ON daily_score(on_date DESC);
"""


def _sqlite_path() -> Path:
    p = Path(settings.db_path)
    if not p.is_absolute():
        # Resolve relative to backend/ working dir
        p = Path(__file__).resolve().parents[2] / p
    return p


@contextmanager
def _sqlite_conn() -> Iterator[sqlite3.Connection]:
    path = _sqlite_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Postgres backend
# ---------------------------------------------------------------------------

_PG_SCHEMA = """
CREATE TABLE IF NOT EXISTS daily_score (
    on_date    DATE PRIMARY KEY,
    score      DOUBLE PRECISION NOT NULL,
    signals    JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_daily_score_date ON daily_score(on_date DESC);
"""


@contextmanager
def _pg_conn():
    """Open a one-shot Postgres connection. Imported lazily so local
    SQLite usage doesn't require psycopg to be installed."""
    import psycopg  # type: ignore

    conn = psycopg.connect(settings.database_url.strip(), autocommit=False)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Unified public API
# ---------------------------------------------------------------------------

def init_db() -> None:
    """Create tables if they don't exist. Called once on app startup.

    Idempotent: safe to call on every cold start (Railway dynos, local
    `uvicorn --reload`, pytest runs).
    """
    if _use_postgres():
        logger.info("DB backend: PostgreSQL (DATABASE_URL detected)")
        with _pg_conn() as conn, conn.cursor() as cur:
            cur.execute(_PG_SCHEMA)
    else:
        logger.info("DB backend: SQLite at %s", _sqlite_path())
        with _sqlite_conn() as conn:
            conn.executescript(_SQLITE_SCHEMA)


def insert_score(on_date: Date, score: float, signals: list[str]) -> None:
    """Upsert today's score. If the user submits multiple times in one day,
    the most recent submission wins (consistent with 'one daily check')."""
    signals_json = json.dumps(signals)

    if _use_postgres():
        with _pg_conn() as conn, conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO daily_score (on_date, score, signals)
                VALUES (%s, %s, %s::jsonb)
                ON CONFLICT (on_date) DO UPDATE SET
                    score      = EXCLUDED.score,
                    signals    = EXCLUDED.signals,
                    created_at = NOW()
                """,
                (on_date, score, signals_json),
            )
    else:
        with _sqlite_conn() as conn:
            conn.execute(
                """
                INSERT INTO daily_score (on_date, score, signals)
                VALUES (?, ?, ?)
                ON CONFLICT(on_date) DO UPDATE SET
                    score      = excluded.score,
                    signals    = excluded.signals,
                    created_at = datetime('now')
                """,
                (on_date.isoformat(), score, signals_json),
            )


def get_recent_scores(days: int = 7) -> list[dict]:
    """Return rows for the last `days` days, most recent first.

    Returns a list of dicts shaped {"date": date, "score": float,
    "signals": list[str]} — same shape regardless of backend.
    """
    days = int(days)

    if _use_postgres():
        with _pg_conn() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT on_date, score, signals
                FROM daily_score
                WHERE on_date >= CURRENT_DATE - make_interval(days => %s)
                ORDER BY on_date DESC
                """,
                (days,),
            )
            out: list[dict] = []
            for on_date, score, signals in cur.fetchall():
                # psycopg returns JSONB as Python list/dict already; defensive
                # str check covers older driver versions / edge cases.
                if isinstance(signals, str):
                    signals = json.loads(signals)
                out.append(
                    {
                        "date": on_date,  # datetime.date
                        "score": float(score),
                        "signals": signals,
                    }
                )
            return out

    with _sqlite_conn() as conn:
        cur = conn.execute(
            """
            SELECT on_date, score, signals
            FROM daily_score
            WHERE on_date >= date('now', ?)
            ORDER BY on_date DESC
            """,
            (f"-{days} days",),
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
