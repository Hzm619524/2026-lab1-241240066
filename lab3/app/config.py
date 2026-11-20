"""Application configuration for the Lab 3 prototype."""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DEFAULT_DB_PATH = DATA_DIR / "app.db"


def _database_path() -> Path:
    """Return the database path, allowing tests to override it."""
    override = os.environ.get("LAB3_DB_PATH")
    return Path(override) if override else DEFAULT_DB_PATH


DB_PATH = _database_path()
APP_TITLE = "金陵风味 · 外卖点餐与配送系统"
DEFAULT_PASSWORD = "123456"
