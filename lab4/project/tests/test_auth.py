"""Unit tests for the first-stage authentication and seed data."""

from __future__ import annotations

import unittest
import uuid
from pathlib import Path

from app.db import Database
from app.enums import UserStatus
from app.repositories.user_repo import UserRepository
from app.services.auth_service import AuthError, AuthService


class AuthServiceTest(unittest.TestCase):
    """Authentication, role checks and customer registration."""

    def setUp(self) -> None:
        data_dir = Path(__file__).resolve().parent.parent / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = data_dir / f"test_{uuid.uuid4().hex}.db"
        self.db = Database(self.db_path)
        self.db.initialize()
        self.auth = AuthService(self.db)
        self.users = UserRepository(self.db)

    def tearDown(self) -> None:
        for suffix in ("", "-wal", "-shm"):
            path = Path(str(self.db_path) + suffix)
            if path.exists():
                path.unlink()

    def test_seed_has_demo_accounts_and_catalog(self) -> None:
        self.assertEqual(self.users.count(), 5)
        stores = self.db.query_all("SELECT name FROM stores ORDER BY id")
        self.assertEqual([row["name"] for row in stores], ["金陵风味", "轻食小馆", "金陵糕点"])
        dishes = self.db.query_all("SELECT COUNT(*) AS total FROM dishes")
        self.assertEqual(dishes[0]["total"], 8)
        skus = self.db.query_all("SELECT COUNT(*) AS total FROM skus")
        self.assertEqual(skus[0]["total"], 11)

    def test_login_customer_success(self) -> None:
        user = self.auth.login("customer", "123456", "customer")
        self.assertEqual(user.username, "customer")
        self.assertEqual([role.code for role in user.roles], ["customer"])

    def test_wrong_password_is_rejected(self) -> None:
        with self.assertRaisesRegex(AuthError, "用户名或密码错误"):
            self.auth.login("customer", "wrong-password", "customer")

    def test_role_not_assigned_is_rejected(self) -> None:
        with self.assertRaisesRegex(AuthError, "没有“商家”角色"):
            self.auth.login("customer", "123456", "merchant")

    def test_demo_account_has_all_roles(self) -> None:
        user = self.auth.login("demo", "123456", "admin")
        self.assertEqual(
            sorted(role.code for role in user.roles),
            ["admin", "courier", "customer", "merchant"],
        )

    def test_disabled_account_is_rejected(self) -> None:
        user = self.users.find_by_username("customer")
        assert user is not None
        self.users.set_status(user.id, UserStatus.DISABLED.value)
        with self.assertRaisesRegex(AuthError, "账号已被封禁"):
            self.auth.login("customer", "123456", "customer")

    def test_register_customer_and_login(self) -> None:
        created = self.auth.register_customer("newstudent", "13900001234", "abc123", "abc123")
        self.assertEqual(created.username, "newstudent")
        self.assertNotIn("abc123", created.password_hash)
        logged_in = self.auth.login("newstudent", "abc123", "customer")
        self.assertEqual(logged_in.id, created.id)

    def test_duplicate_username_is_rejected(self) -> None:
        with self.assertRaisesRegex(AuthError, "用户名已存在"):
            self.auth.register_customer("customer", "13900001234", "abc123", "abc123")

    def test_duplicate_phone_is_rejected(self) -> None:
        with self.assertRaisesRegex(AuthError, "手机号已注册"):
            self.auth.register_customer("anotheruser", "13800000001", "abc123", "abc123")

    def test_invalid_phone_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "手机号格式不正确"):
            self.auth.register_customer("anotheruser", "12345", "abc123", "abc123")

    def test_password_mismatch_is_rejected(self) -> None:
        with self.assertRaisesRegex(AuthError, "两次输入的密码不一致"):
            self.auth.register_customer("anotheruser", "13900001234", "abc123", "abc124")

    def test_change_password(self) -> None:
        user = self.auth.login("customer", "123456", "customer")
        self.auth.change_password(user.id, "123456", "newpass")
        with self.assertRaises(AuthError):
            self.auth.login("customer", "123456", "customer")
        self.assertEqual(self.auth.login("customer", "newpass", "customer").id, user.id)

    def test_login_empty_fields(self) -> None:
        with self.assertRaisesRegex(AuthError, "请输入用户名和密码"):
            self.auth.login("", "", "customer")

    def test_login_invalid_role(self) -> None:
        with self.assertRaisesRegex(AuthError, "请选择正确的登录角色"):
            self.auth.login("customer", "123456", "unknown")

    def test_login_unknown_user(self) -> None:
        with self.assertRaisesRegex(AuthError, "用户名或密码错误"):
            self.auth.login("nobody", "123456", "customer")

    def test_register_invalid_username(self) -> None:
        with self.assertRaisesRegex(ValueError, "用户名需以字母开头"):
            self.auth.register_customer("1", "13900001234", "abc123", "abc123")

    def test_register_short_password(self) -> None:
        with self.assertRaisesRegex(ValueError, "密码至少 6 位"):
            self.auth.register_customer("shortpw", "13900001234", "123", "123")

    def test_change_password_rejects_wrong_old_password(self) -> None:
        user = self.auth.login("customer", "123456", "customer")
        with self.assertRaisesRegex(AuthError, "原密码错误"):
            self.auth.change_password(user.id, "wrong", "newpass")

    def test_change_password_rejects_unknown_user(self) -> None:
        with self.assertRaisesRegex(AuthError, "用户不存在"):
            self.auth.change_password(99999, "123456", "newpass")

    def test_change_password_rejects_short_new_password(self) -> None:
        user = self.auth.login("customer", "123456", "customer")
        with self.assertRaisesRegex(ValueError, "密码至少 6 位"):
            self.auth.change_password(user.id, "123456", "123")


if __name__ == "__main__":
    unittest.main()
