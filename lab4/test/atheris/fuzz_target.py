"""Atheris harness for the Lab 4 pure Python analysis targets."""

from __future__ import annotations

import sys
from pathlib import Path

import atheris

PROJECT = Path(__file__).resolve().parents[2] / "project"
sys.path.insert(0, str(PROJECT))

with atheris.instrument_imports():
    from app.analysis_targets import get_phone, parse_int


def test_one_input(data: bytes) -> None:
    """Exercise parse_int and get_phone with arbitrary bytes."""
    text = data[:64].decode("utf-8", errors="ignore")
    parse_int(text)
    if len(data) % 2 == 0:
        get_phone({"phone": text})
    else:
        get_phone(None)


atheris.Setup(sys.argv, test_one_input)
atheris.Fuzz()
