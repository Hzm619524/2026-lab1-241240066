"""Regression tests for the Lab 4 repaired defects."""

from __future__ import annotations

import json
import sqlite3
import unittest
import uuid
from pathlib import Path

from app.analysis_targets import (
    find_user_by_name,
    get_phone,
    load_json,
    parse_int,
    read_config,
)
from app.services.order_service import ORDER_TRANSITIONS


class AnalysisFixTest(unittest.TestCase):
    """Each repaired defect has a regression test."""

    def test_sql_injection_is_parameterized(self) -> None:
        conn = sqlite3.connect(":memory:")
        try:
            conn.row_factory = sqlite3.Row
            conn.execute("CREATE TABLE users(username TEXT, phone TEXT)")
            conn.execute("INSERT INTO users VALUES ('alice', '13800000000')")
            self.assertIsNotNone(find_user_by_name(conn, "alice"))
            self.assertIsNone(find_user_by_name(conn, "alice' OR '1'='1"))
        finally:
            conn.close()

    def test_get_phone_handles_none_and_wrong_types(self) -> None:
        self.assertIsNone(get_phone(None))
        self.assertIsNone(get_phone("not-a-user"))
        self.assertEqual(get_phone({"phone": "13800000000"}), "13800000000")

    def test_read_config_uses_context_manager(self) -> None:
        path = Path(__file__).resolve().parent / f"config_{uuid.uuid4().hex}.txt"
        try:
            path.write_text("port=8080", encoding="utf-8")
            self.assertEqual(read_config(str(path)), "port=8080")
            path.write_text("", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "empty config"):
                read_config(str(path))
        finally:
            path.unlink(missing_ok=True)

    def test_parse_int_does_not_hide_programming_errors(self) -> None:
        self.assertEqual(parse_int("42"), 42)
        self.assertIsNone(parse_int("abc"))
        self.assertIsNone(parse_int(None))

    def test_json_loading(self) -> None:
        path = Path(__file__).resolve().parent / f"data_{uuid.uuid4().hex}.json"
        try:
            path.write_text(json.dumps({"ok": True}), encoding="utf-8")
            self.assertEqual(load_json(str(path)), {"ok": True})
        finally:
            path.unlink(missing_ok=True)

    def test_completed_order_is_terminal(self) -> None:
        self.assertEqual(ORDER_TRANSITIONS["已完成"], set())
        self.assertNotIn("已退款", ORDER_TRANSITIONS["已完成"])


if __name__ == "__main__":
    unittest.main()
