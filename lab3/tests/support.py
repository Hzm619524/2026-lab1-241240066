"""Shared database test fixture for the stage-two tests."""

from __future__ import annotations

import unittest
import uuid
from pathlib import Path

from app.db import Database


class DbTestCase(unittest.TestCase):
    """Create an isolated database under the project data directory."""

    def setUp(self) -> None:
        data_dir = Path(__file__).resolve().parent.parent / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = data_dir / f"test_{uuid.uuid4().hex}.db"
        self.db = Database(self.db_path)
        self.db.initialize()

    def tearDown(self) -> None:
        for suffix in ("", "-wal", "-shm"):
            path = Path(str(self.db_path) + suffix)
            if path.exists():
                path.unlink()

    def sku_id(self, dish_name: str, spec_name: str) -> int:
        """Find a seeded SKU id by dish and specification."""
        row = self.db.query_one(
            """
            SELECT s.id FROM skus s
            JOIN dishes d ON d.id = s.dish_id
            WHERE d.name = ? AND s.spec_name = ?
            """,
            (dish_name, spec_name),
        )
        if row is None:
            raise AssertionError(f"SKU not found: {dish_name} {spec_name}")
        return int(row["id"])
