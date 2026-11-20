"""User and role persistence."""

from __future__ import annotations

import sqlite3

from app.db import Database
from app.models import Role, User


class UserRepository:
    """Database access for users and their roles."""

    def __init__(self, db: Database) -> None:
        self.db = db

    @staticmethod
    def _roles_for(conn: sqlite3.Connection, user_id: int) -> list[Role]:
        rows = conn.execute(
            """
            SELECT r.id, r.code, r.name
            FROM roles r
            JOIN user_roles ur ON ur.role_id = r.id
            WHERE ur.user_id = ?
            ORDER BY r.id
            """,
            (user_id,),
        ).fetchall()
        return [Role(id=row["id"], code=row["code"], name=row["name"]) for row in rows]

    def _to_user(self, conn: sqlite3.Connection, row: sqlite3.Row) -> User:
        return User(
            id=row["id"],
            username=row["username"],
            phone=row["phone"],
            password_hash=row["password_hash"],
            status=row["status"],
            created_at=row["created_at"],
            roles=self._roles_for(conn, row["id"]),
        )

    def find_by_username(self, username: str) -> User | None:
        """Find a user by exact username."""
        conn = self.db.connect()
        try:
            row = conn.execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()
            return self._to_user(conn, row) if row else None
        finally:
            conn.close()

    def find_by_id(self, user_id: int) -> User | None:
        """Find a user by primary key."""
        conn = self.db.connect()
        try:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            return self._to_user(conn, row) if row else None
        finally:
            conn.close()

    def username_exists(self, username: str) -> bool:
        """Return True when a username is already taken."""
        return self.db.query_one("SELECT 1 FROM users WHERE username = ?", (username,)) is not None

    def phone_exists(self, phone: str) -> bool:
        """Return True when a phone number is already registered."""
        return self.db.query_one("SELECT 1 FROM users WHERE phone = ?", (phone,)) is not None

    def create(self, username: str, phone: str, password_hash: str, role_codes: list[str]) -> User:
        """Create a user and assign roles in one transaction."""
        conn = self.db.connect()
        try:
            conn.execute("BEGIN")
            cursor = conn.execute(
                "INSERT INTO users(username, phone, password_hash) VALUES (?, ?, ?)",
                (username, phone, password_hash),
            )
            user_id = int(cursor.lastrowid)
            for role_code in role_codes:
                role = conn.execute(
                    "SELECT id FROM roles WHERE code = ?", (role_code,)
                ).fetchone()
                if role is None:
                    raise ValueError(f"未知角色：{role_code}")
                conn.execute(
                    "INSERT INTO user_roles(user_id, role_id) VALUES (?, ?)",
                    (user_id, role["id"]),
                )
            conn.commit()
        except sqlite3.IntegrityError as exc:
            conn.rollback()
            raise ValueError("用户名或手机号已存在") from exc
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        created = self.find_by_id(user_id)
        if created is None:
            raise RuntimeError("创建用户后无法读取用户")
        return created

    def set_status(self, user_id: int, status: str) -> None:
        """Change an account status, for example ACTIVE or DISABLED."""
        conn = self.db.connect()
        try:
            conn.execute("UPDATE users SET status = ? WHERE id = ?", (status, user_id))
            conn.commit()
        finally:
            conn.close()

    def count(self) -> int:
        """Return the number of accounts."""
        row = self.db.query_one("SELECT COUNT(*) AS total FROM users")
        return int(row["total"]) if row else 0

    def list_all(self) -> list[User]:
        """Return all users with roles, ordered by id."""
        conn = self.db.connect()
        try:
            rows = conn.execute("SELECT * FROM users ORDER BY id").fetchall()
            return [self._to_user(conn, row) for row in rows]
        finally:
            conn.close()
