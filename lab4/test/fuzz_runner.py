"""A small deterministic fuzz harness for the Lab 4 Python project.

Atheris/AFL++ are not available in this environment, so the harness uses a
seeded random generator and a small mutation corpus.  It records any input
that produces an unexpected exception instead of a handled domain error.
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "project"))

from app.analysis_targets import get_phone, parse_int  # noqa: E402

SEED = 20261216
ITERATIONS = 5000


def main() -> int:
    rng = random.Random(SEED)
    findings: list[dict[str, object]] = []
    corpus: list[object] = [None, "", "123", "abc", "{}", [], {}, 0, -1, 1.5]
    for index in range(ITERATIONS):
        value = rng.choice(corpus)
        if rng.random() < 0.2:
            value = str(rng.choice(corpus)) + str(rng.randint(-100, 100))
        try:
            parse_int(value)
        except Exception as exc:  # noqa: BLE001
            findings.append({"iteration": index, "target": "parse_int", "input": repr(value), "error": repr(exc)})
        try:
            get_phone(value)
        except Exception as exc:  # noqa: BLE001
            findings.append({"iteration": index, "target": "get_phone", "input": repr(value), "error": repr(exc)})
        if len(findings) >= 20:
            break
    print(json.dumps({"seed": SEED, "iterations": ITERATIONS, "findings": len(findings)}, ensure_ascii=False))
    for item in findings[:5]:
        print(item)
    out = Path(__file__).resolve().parent / "fuzz_findings.json"
    out.write_text(json.dumps(findings, ensure_ascii=False, indent=2), encoding="utf-8")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
