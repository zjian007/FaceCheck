"""
Database layer for FaceCheck.

Two backends behind one small public API:

  - **SQLite** (default, local dev / tests) — stdlib `sqlite3`, no ORM.
  - **PostgreSQL** (production) — chosen automatically when `DATABASE_URL`
    is set (Railway, Render, Heroku-style envs all inject this).

The caller never has to know which engine is behind it.

Schema (multi-user):
  - `users`        — one row per account (email + bcrypt password hash).
  - `daily_score`  — one row per (user, calendar day). Composite primary
                     key (user_id, on_date).

Tables are created on startup with `CREATE TABLE IF NOT EXISTS`. The one
non-trivial case — upgrading a pre-existing single-user `daily_score`
table to the multi-user shape — is handled by `_migrate_legacy_*` below:
the old table is dropped and recreated. This runs at most once.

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
# Schemas
# ---------------------------------------------------------------------------

_SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    email         TEXT NOT NULL UNIQUE,        -- stored lower-cased
    password_hash TEXT NOT NULL,               -- bcrypt
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS daily_score (
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    on_date    TEXT NOT NULL,                  -- ISO date 'YYYY-MM-DD'
    score      REAL NOT NULL,
    signals    TEXT NOT NULL,                  -- JSON array of signal labels
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (user_id, on_date)
);

CREATE INDEX IF NOT EXISTS idx_daily_score_user_date
    ON daily_score(user_id, on_date DESC);
"""

_PG_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            BIGSERIAL PRIMARY KEY,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS daily_score (
    user_id    BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    on_date    DATE NOT NULL,
    score      DOUBLE PRECISION NOT NULL,
    signals    JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, on_date)
);

CREATE INDEX IF NOT EXISTS idx_daily_score_user_date
    ON daily_score(user_id, on_date DESC);
"""


# ---------------------------------------------------------------------------
# SQLite backend
# ---------------------------------------------------------------------------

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
    # SQLite ignores foreign keys unless this is switched on per-connection.
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Postgres backend
# ---------------------------------------------------------------------------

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
# One-time legacy migration
# ---------------------------------------------------------------------------
# The pre-multi-user `daily_score` table had `on_date` as its sole primary
# key and no `user_id` column. We can't ALTER into a composite-key shape
# cleanly across both engines, and (per the project decision) the few test
# rows in it are disposable — so we just drop and recreate it.

def _sqlite_daily_score_is_legacy(conn: sqlite3.Connection) -> bool:
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='daily_score'"
    ).fetchone()
    if row is None:
        return False  # fresh DB — nothing to migrate
    cols = {r[1] for r in conn.execute("PRAGMA table_info(daily_score)")}
    return "user_id" not in cols


def _pg_daily_score_is_legacy(cur) -> bool:
    cur.execute(
        "SELECT 1 FROM information_schema.tables WHERE table_name = 'daily_score'"
    )
    if cur.fetchone() is None:
        return False  # fresh DB
    cur.execute(
        """
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'daily_score' AND column_name = 'user_id'
        """
    )
    return cur.fetchone() is None


# ---------------------------------------------------------------------------
# Unified public API — schema
# ---------------------------------------------------------------------------

def init_db() -> None:
    """Create/upgrade tables. Called once on app startup.

    Idempotent: safe to call on every cold start (Railway redeploys, local
    `uvicorn --reload`, pytest runs).
    """
    if _use_postgres():
        logger.info("DB backend: PostgreSQL (DATABASE_URL detected)")
        with _pg_conn() as conn, conn.cursor() as cur:
            if _pg_daily_score_is_legacy(cur):
                logger.warning(
                    "Migrating: dropping legacy single-user daily_score table"
                )
                cur.execute("DROP TABLE IF EXISTS daily_score")
            cur.execute(_PG_SCHEMA)
    else:
        logger.info("DB backend: SQLite at %s", _sqlite_path())
        with _sqlite_conn() as conn:
            if _sqlite_daily_score_is_legacy(conn):
                logger.warning(
                    "Migrating: dropping legacy single-user daily_score table"
                )
                conn.execute("DROP TABLE IF EXISTS daily_score")
            conn.executescript(_SQLITE_SCHEMA)


# ---------------------------------------------------------------------------
# Unified public API — users
# ---------------------------------------------------------------------------

def create_user(email: str, password_hash: str) -> dict:
    """Insert a new account. Returns {"id", "email"}.

    Raises ValueError if the email is already registered.
    """
    email = email.strip().lower()

    if _use_postgres():
        from psycopg import errors as pg_errors  # type: ignore

        with _pg_conn() as conn, conn.cursor() as cur:
            try:
                cur.execute(
                    "INSERT INTO users (email, password_hash) "
                    "VALUES (%s, %s) RETURNING id",
                    (email, password_hash),
                )
            except pg_errors.UniqueViolation as e:
                raise ValueError("email already registered") from e
            new_id = cur.fetchone()[0]
        return {"id": int(new_id), "email": email}

    with _sqlite_conn() as conn:
        try:
            cur = conn.execute(
                "INSERT INTO users (email, password_hash) VALUES (?, ?)",
                (email, password_hash),
            )
        except sqlite3.IntegrityError as e:
            raise ValueError("email already registered") from e
        return {"id": int(cur.lastrowid), "email": email}


def get_user_by_email(email: str) -> dict | None:
    """Look up a user for login. Includes password_hash. None if not found."""
    email = email.strip().lower()

    if _use_postgres():
        with _pg_conn() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id, email, password_hash FROM users WHERE email = %s",
                (email,),
            )
            row = cur.fetchone()
        if row is None:
            return None
        return {"id": int(row[0]), "email": row[1], "password_hash": row[2]}

    with _sqlite_conn() as conn:
        row = conn.execute(
            "SELECT id, email, password_hash FROM users WHERE email = ?",
            (email,),
        ).fetchone()
    if row is None:
        return None
    return {
        "id": int(row["id"]),
        "email": row["email"],
        "password_hash": row["password_hash"],
    }


def get_user_by_id(user_id: int) -> dict | None:
    """Look up a user by id. Returns {"id", "email"} or None.

    Deliberately omits password_hash — used to resolve an auth token.
    """
    if _use_postgres():
        with _pg_conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT id, email FROM users WHERE id = %s", (user_id,))
            row = cur.fetchone()
        if row is None:
            return None
        return {"id": int(row[0]), "email": row[1]}

    with _sqlite_conn() as conn:
        row = conn.execute(
            "SELECT id, email FROM users WHERE id = ?", (user_id,)
        ).fetchone()
    if row is None:
        return None
    return {"id": int(row["id"]), "email": row["email"]}


# ---------------------------------------------------------------------------
# Unified public API — scores
# ---------------------------------------------------------------------------

def insert_score(
    user_id: int, on_date: Date, score: float, signals: list[str]
) -> None:
    """Upsert one user's score for one day. If the same (user, day) is
    submitted again, the most recent submission wins — consistent with
    'one daily check' and with backfilling a historical photo."""
    signals_json = json.dumps(signals)

    if _use_postgres():
        with _pg_conn() as conn, conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO daily_score (user_id, on_date, score, signals)
                VALUES (%s, %s, %s, %s::jsonb)
                ON CONFLICT (user_id, on_date) DO UPDATE SET
                    score      = EXCLUDED.score,
                    signals    = EXCLUDED.signals,
                    created_at = NOW()
                """,
                (user_id, on_date, score, signals_json),
            )
    else:
        with _sqlite_conn() as conn:
            conn.execute(
                """
                INSERT INTO daily_score (user_id, on_date, score, signals)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id, on_date) DO UPDATE SET
                    score      = excluded.score,
                    signals    = excluded.signals,
                    created_at = datetime('now')
                """,
                (user_id, on_date.isoformat(), score, signals_json),
            )


def get_recent_scores(user_id: int, days: int = 30) -> list[dict]:
    """Return one user's score rows for the last `days` days, newest first.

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
                WHERE user_id = %s
                  AND on_date >= CURRENT_DATE - make_interval(days => %s)
                ORDER BY on_date DESC
                """,
                (user_id, days),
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
            WHERE user_id = ?
              AND on_date >= date('now', ?)
            ORDER BY on_date DESC
            """,
            (user_id, f"-{days} days"),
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
