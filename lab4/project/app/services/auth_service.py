"""Authentication and customer registration use cases."""

from __future__ import annotations

from app.db import Database
from app.enums import ROLE_LABELS, RoleCode, UserStatus
from app.models import User
from app.repositories.user_repo import UserRepository
from app.security import (
    hash_password,
    validate_password,
    validate_phone,
    validate_username,
    verify_password,
)


class AuthError(Exception):
    """A user-facing authentication error."""


class AuthService:
    """Login, role selection and customer self-registration."""

    def __init__(self, db: Database) -> None:
        self.db = db
        self.users = UserRepository(db)

    def login(self, username: str, password: str, role_code: str) -> User:
        """Authenticate a user for a selected role."""
        username = username.strip()
        if not username or not password:
            raise AuthError("请输入用户名和密码")
        if role_code not in ROLE_LABELS:
            raise AuthError("请选择正确的登录角色")

        user = self.users.find_by_username(username)
        if user is None or not verify_password(password, user.password_hash):
            raise AuthError("用户名或密码错误")
        if user.status != UserStatus.ACTIVE.value:
            raise AuthError("账号已被封禁，请联系平台管理员")
        if role_code not in {role.code for role in user.roles}:
            raise AuthError(f"该账号没有“{ROLE_LABELS[role_code]}”角色")
        return user

    def register_customer(
        self,
        username: str,
        phone: str,
        password: str,
        confirm_password: str,
    ) -> User:
        """Register a new customer account."""
        username = validate_username(username)
        phone = validate_phone(phone)
        validate_password(password)
        if password != confirm_password:
            raise AuthError("两次输入的密码不一致")
        if self.users.username_exists(username):
            raise AuthError("用户名已存在")
        if self.users.phone_exists(phone):
            raise AuthError("手机号已注册")
        try:
            return self.users.create(
                username=username,
                phone=phone,
                password_hash=hash_password(password),
                role_codes=[RoleCode.CUSTOMER.value],
            )
        except ValueError as exc:
            raise AuthError(str(exc)) from exc

    def change_password(self, user_id: int, old_password: str, new_password: str) -> None:
        """Change a password after verifying the old one."""
        user = self.users.find_by_id(user_id)
        if user is None:
            raise AuthError("用户不存在")
        if not verify_password(old_password, user.password_hash):
            raise AuthError("原密码错误")
        validate_password(new_password)
        conn = self.db.connect()
        try:
            conn.execute(
                "UPDATE users SET password_hash = ? WHERE id = ?",
                (hash_password(new_password), user_id),
            )
            conn.commit()
        finally:
            conn.close()
