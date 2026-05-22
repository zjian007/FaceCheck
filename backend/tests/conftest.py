"""Shared pytest fixtures for the FaceCheck backend test suite."""
from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from app.config import settings


@pytest.fixture(scope="session", autouse=True)
def _isolated_db():
    """Run the whole suite against a throwaway SQLite file.

    Keeps tests from touching the real dev database, makes auth tests
    repeatable, and forces SQLite mode even if DATABASE_URL is set in the
    environment. The schema is created once up front.
    """
    tmp = Path(tempfile.gettempdir()) / "facecheck_test.db"
    if tmp.exists():
        tmp.unlink()

    settings.db_path = str(tmp)
    settings.database_url = ""  # force SQLite

    from app.db.database import init_db

    init_db()
    yield
    if tmp.exists():
        tmp.unlink()
