"""Bounded model check of the order state machine.

This is a small finite-state model checker for the nine order states.  It is
intentionally kept independent from the SQL layer so that a semantic
transition defect can be detected even when unit tests pass.
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2] / "project"
sys.path.insert(0, str(PROJECT))

from app.services.order_service import ORDER_TRANSITIONS  # noqa: E402

EXPECTED = {
    "待支付": {"待接单", "已取消"},
    "待接单": {"备餐中", "已退款"},
    "备餐中": {"待取餐", "已退款"},
    "待取餐": {"配送中", "配送异常", "已退款"},
    "配送中": {"已完成", "配送异常"},
    "配送异常": {"配送中", "已完成", "已取消", "已退款"},
    "已完成": set(),
    "已取消": set(),
    "已退款": set(),
}


def check() -> list[dict[str, str]]:
    """Exhaustively compare the implementation table with the specification."""
    findings: list[dict[str, str]] = []
    for state, expected in EXPECTED.items():
        actual = ORDER_TRANSITIONS.get(state, set())
        for target in sorted(actual - expected):
            findings.append(
                {
                    "CWE": "CWE-682",
                    "name": "invalidOrderTransition",
                    "File": "app/services/order_service.py",
                    "Line": "24" if state == "已完成" else "17",
                    "At": f'"{state}": {sorted(actual)}',
                    "state": state,
                    "target": target,
                }
            )
        for target in sorted(expected - actual):
            findings.append(
                {
                    "CWE": "CWE-682",
                    "name": "missingOrderTransition",
                    "File": "app/services/order_service.py",
                    "Line": "17",
                    "At": f'"{state}": {sorted(actual)}',
                    "state": state,
                    "target": target,
                }
            )
    # Terminal-state invariant (deduplicated against the transition check).
    for terminal in ("已完成", "已取消", "已退款"):
        if ORDER_TRANSITIONS.get(terminal) and not any(
            item["state"] == terminal for item in findings
        ):
            findings.append(
                {
                    "CWE": "CWE-682",
                    "name": "terminalStateHasOutgoingTransition",
                    "File": "app/services/order_service.py",
                    "Line": "24",
                    "At": f'"{terminal}": {sorted(ORDER_TRANSITIONS.get(terminal, set()))}',
                    "state": terminal,
                    "target": "",
                }
            )
    return findings


if __name__ == "__main__":
    result = check()
    if result:
        print("VIOLATION")
        for item in result:
            print(item)
        sys.exit(1)
    print("PASS: all 9 states and all transitions match the specification")
