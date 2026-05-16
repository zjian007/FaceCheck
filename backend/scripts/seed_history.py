"""
Dev-only: seed (or clear) the daily_score table so the History chart and
trend logic have data without waiting a month.

Run from the backend/ directory.

Seed (insert synthetic rows):
    python scripts/seed_history.py --days 30
    python scripts/seed_history.py --days 30 --force      # overwrite existing rows

Clear (remove synthetic rows again):
    python scripts/seed_history.py --clear --days 30      # delete last 30 days, KEEP today
    python scripts/seed_history.py --clear --all          # delete every row in the table

The seeder writes to the same SQLite database the API uses (DB_PATH from .env).
Both seed and clear modes preserve today's row by default, so any real selfie
you have already taken today is safe.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from datetime import date as Date, timedelta
from pathlib import Path

# Make the script runnable as `python scripts/seed_history.py` from backend/.
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.db.database import connect, init_db  # noqa: E402


SIGNAL_LIBRARY = [
    "periorbital darkness",
    "lip pallor",
    "skin dullness",
    "eye redness",
    "puffiness under eyes",
    "uneven skin tone",
    "fatigue look",
    "tension in jaw",
]


def synth_score(day_offset: int, rng: random.Random) -> tuple[float, list[str]]:
    """
    Build (score, signals) for a day `day_offset` days before today.
    Pattern: gentle 4-week sinusoid around ~4.2, plus mild noise, plus an
    occasional spike to simulate a rough day.
    """
    base = 4.2 + 1.4 * math.sin(day_offset / 4.0)
    score = base + rng.uniform(-0.6, 0.6)

    if rng.random() < 0.10:
        score += rng.uniform(2.0, 3.5)

    score = max(1.0, min(9.5, round(score, 1)))

    if score < 3.5:
        signals: list[str] = []
    elif score < 5.5:
        signals = rng.sample(SIGNAL_LIBRARY, k=1)
    elif score < 7.0:
        signals = rng.sample(SIGNAL_LIBRARY, k=2)
    else:
        signals = rng.sample(SIGNAL_LIBRARY, k=3)

    return score, signals


def _existing_dates(conn) -> set[str]:
    cur = conn.execute("SELECT on_date FROM daily_score")
    return {row["on_date"] for row in cur.fetchall()}


def do_seed(days: int, force: bool, seed: int) -> int:
    rng = random.Random(seed)
    today = Date.today()
    inserted = overwrote = skipped = 0

    with connect() as conn:
        present = _existing_dates(conn)

        for offset in range(days, 0, -1):
            d = today - timedelta(days=offset)
            iso = d.isoformat()

            if iso in present and not force:
                skipped += 1
                continue

            score, signals = synth_score(offset, rng)

            conn.execute(
                """
                INSERT INTO daily_score (on_date, score, signals)
                VALUES (?, ?, ?)
                ON CONFLICT(on_date) DO UPDATE SET
                    score = excluded.score,
                    signals = excluded.signals,
                    created_at = datetime('now')
                """,
                (iso, score, json.dumps(signals)),
            )

            if iso in present:
                overwrote += 1
            else:
                inserted += 1

    print(
        f"Seeded {inserted} new days, overwrote {overwrote}, "
        f"skipped {skipped} (already present)."
    )
    print("Open /history in the app -- the chart should now have a populated trend line.")
    return 0


def do_clear(days: int, wipe_all: bool) -> int:
    today = Date.today()
    today_iso = today.isoformat()

    with connect() as conn:
        if wipe_all:
            cur = conn.execute("DELETE FROM daily_score")
            removed = cur.rowcount
            print(f"Cleared {removed} row(s). Table is now empty.")
            return 0

        # Default: delete rows in [today-days, today-1] (today is preserved).
        oldest = (today - timedelta(days=days)).isoformat()
        latest_excluded = (today - timedelta(days=1)).isoformat()

        cur = conn.execute(
            """
            DELETE FROM daily_score
            WHERE on_date >= ? AND on_date <= ?
            """,
            (oldest, latest_excluded),
        )
        removed = cur.rowcount

    print(
        f"Cleared {removed} row(s) in window [{oldest} .. {latest_excluded}]. "
        f"Today's row ({today_iso}) was preserved."
    )
    print("Tip: pass --all to also wipe today's row.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Seed or clear FaceCheck daily_score for development."
    )
    parser.add_argument(
        "--days",
        type=int,
        default=30,
        help="Window size in days (default 30). Used by both seed and clear modes.",
    )
    parser.add_argument(
        "--clear",
        action="store_true",
        help="Remove rows instead of inserting them.",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="With --clear: wipe every row, including today's. Ignored otherwise.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="With seed mode: overwrite rows that already exist.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="RNG seed for reproducible synthetic data (default 42).",
    )
    args = parser.parse_args()

    if not 1 <= args.days <= 365:
        parser.error("--days must be between 1 and 365")

    if args.force and args.clear:
        parser.error("--force and --clear are mutually exclusive")

    if args.all and not args.clear:
        parser.error("--all only makes sense with --clear")

    init_db()  # ensure the table exists

    if args.clear:
        return do_clear(days=args.days, wipe_all=args.all)
    return do_seed(days=args.days, force=args.force, seed=args.seed)


if __name__ == "__main__":
    raise SystemExit(main())
