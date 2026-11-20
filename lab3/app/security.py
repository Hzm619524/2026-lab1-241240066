"""Password hashing and simple input validation helpers."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets

PBKDF2_ITERATIONS = 120_000
_ALGORITHM = "pbkdf2_sha256"
_USERNAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{2,19}$")
_PHONE_RE = re.compile(r"^1\d{10}$")


def hash_password(password: str) -> str:
    """Hash a password with a random salt using PBKDF2-HMAC-SHA256."""
    if not password:
        raise ValueError("密码不能为空")
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        PBKDF2_ITERATIONS,
    ).hex()
    return f"{_ALGORITHM}${PBKDF2_ITERATIONS}${salt}${digest}"


def verify_password(password: str, encoded: str) -> bool:
    """Return True when the password matches the stored PBKDF2 hash."""
    try:
        algorithm, iterations_text, salt, expected = encoded.split("$", 3)
        iterations = int(iterations_text)
    except (ValueError, AttributeError):
        return False
    if algorithm != _ALGORITHM or iterations <= 0:
        return False
    actual = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        iterations,
    ).hex()
    return hmac.compare_digest(actual, expected)


def validate_username(username: str) -> str:
    """Validate and normalize a username."""
    value = username.strip()
    if not _USERNAME_RE.fullmatch(value):
        raise ValueError("用户名需以字母开头，3-20 位字母、数字或下划线")
    return value


def validate_phone(phone: str) -> str:
    """Validate and normalize a mainland China mobile number."""
    value = phone.strip()
    if not _PHONE_RE.fullmatch(value):
        raise ValueError("手机号格式不正确，应为 11 位数字")
    return value


def validate_password(password: str) -> str:
    """Validate a plain-text password before hashing."""
    if len(password) < 6:
        raise ValueError("密码至少 6 位")
    if len(password) > 64:
        raise ValueError("密码不能超过 64 位")
    return password
