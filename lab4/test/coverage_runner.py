"""Measure line coverage of the authentication subfunction with stdlib trace."""

from __future__ import annotations

import io
import json
import sys
import trace
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "project"
sys.path.insert(0, str(PROJECT))


def main() -> None:
    output_dir = ROOT / "test" / "coverage_cover"
    output_dir.mkdir(exist_ok=True)
    tracer = trace.Trace(
        count=1,
        trace=0,
        ignoredirs=[sys.prefix, sys.exec_prefix],
    )
    suite = unittest.defaultTestLoader.discover(
        str(PROJECT / "tests"), pattern="test_auth.py"
    )
    runner = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0)
    result = tracer.runfunc(runner.run, suite)
    tracer.results().write_results(show_missing=True, coverdir=str(output_dir))
    print(f"tests={result.testsRun} failures={len(result.failures)} errors={len(result.errors)}")
    cover = output_dir / "app.services.auth_service.cover"
    if not cover.exists():
        candidates = list(output_dir.glob("*auth_service*"))
        print("cover files:", [str(path) for path in candidates])
        return
    lines = cover.read_text(encoding="utf-8").splitlines()
    executable = 0
    missing = 0
    for line in lines:
        stripped = line.strip()
        if stripped.startswith(">>>>>>"):
            executable += 1
            missing += 1
        elif stripped and (stripped[0].isdigit() or stripped.startswith(".") or stripped.startswith("1")):
            executable += 1
    coverage = 100.0 if executable == 0 else (executable - missing) / executable * 100
    summary = {
        "module": "app/services/auth_service.py",
        "tests": result.testsRun,
        "executable_lines": executable,
        "missed_lines": missing,
        "line_coverage_percent": round(coverage, 1),
    }
    (ROOT / "test" / "coverage_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(summary)


if __name__ == "__main__":
    main()
