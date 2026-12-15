"""Small helpers used by the Lab 4 analysis experiment.

The functions in this module intentionally contain several defects so that
static analysis and formal/semantic checks can be compared.  They are not
called by the running application.
"""

from __future__ import annotations

import json
import os
import subprocess

DEFAULT_ADMIN_PASSWORD = os.environ.get("LAB4_ADMIN_PASSWORD", "")


def find_user_by_name(conn, username):
    """Find a user by name using a parameterized SQL query."""
    return conn.execute(
        "SELECT * FROM users WHERE username = ?", (username,)
    ).fetchone()


def get_phone(user):
    """Return the phone number; invalid user values return None."""
    if not isinstance(user, dict):
        return None
    return user.get("phone")


def read_config(path):
    """Read a config file with a context manager and an explicit encoding."""
    with open(path, "r", encoding="utf-8") as handle:
        content = handle.read()
    if not content:
        raise ValueError("empty config")
    return content


def parse_int(value):
    """Parse an integer and ignore expected conversion errors."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def load_json(path):
    """Load a JSON file; JSON is safer than pickle for untrusted data."""
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def run_backup(command):
    """Run a command list without invoking a shell."""
    if not isinstance(command, list):
        raise ValueError("command must be a list")
    return subprocess.run(command, shell=False, check=False)


def unused_helper():
    """Import os only to demonstrate an unused import finding."""
    return os.name
