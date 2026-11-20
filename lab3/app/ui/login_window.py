"""Login and customer registration windows."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from app.config import APP_TITLE
from app.db import Database
from app.enums import RoleCode
from app.services.auth_service import AuthError, AuthService

ROLE_OPTIONS = [
    ("顾客", RoleCode.CUSTOMER.value),
    ("商家", RoleCode.MERCHANT.value),
    ("配送员", RoleCode.COURIER.value),
    ("管理员", RoleCode.ADMIN.value),
]


class LoginWindow(tk.Tk):
    """The application entry point."""

    def __init__(self, db: Database) -> None:
        super().__init__()
        self.db = db
        self.auth = AuthService(db)
        self.title(APP_TITLE)
        self.geometry("460x800")
        self.resizable(False, False)
        self.configure(bg="#FFF7F2")
        self._build()

    def _build(self) -> None:
        header = tk.Frame(self, bg="#FF6B35", height=180)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header,
            text="金陵风味",
            bg="#FF6B35",
            fg="white",
            font=("Microsoft YaHei", 28, "bold"),
        ).pack(pady=(34, 2))
        tk.Label(
            header,
            text="外卖点餐与配送系统 · 课程原型",
            bg="#FF6B35",
            fg="#FFE3D6",
            font=("Microsoft YaHei", 11),
        ).pack()

        card = tk.Frame(self, bg="white", highlightthickness=1, highlightbackground="#F1D8CC")
        card.pack(fill="x", padx=32, pady=(26, 0))

        tk.Label(
            card,
            text="账号登录",
            bg="white",
            fg="#1F2937",
            font=("Microsoft YaHei", 16, "bold"),
        ).pack(anchor="w", padx=24, pady=(20, 2))
        tk.Label(
            card,
            text="一个账号可拥有多个角色，登录时选择工作台。",
            bg="white",
            fg="#6B7280",
            font=("Microsoft YaHei", 9),
            wraplength=360,
            justify="left",
        ).pack(anchor="w", padx=24, pady=(0, 14))

        self.username_var = tk.StringVar(value="customer")
        self.password_var = tk.StringVar(value="123456")
        self.role_var = tk.StringVar(value=ROLE_OPTIONS[0][0])

        self._field(card, "用户名", self.username_var, show=None)
        self._field(card, "密码", self.password_var, show="*")

        tk.Label(
            card,
            text="登录角色",
            bg="white",
            fg="#374151",
            font=("Microsoft YaHei", 10, "bold"),
        ).pack(anchor="w", padx=24, pady=(10, 4))
        role_box = ttk.Combobox(
            card,
            textvariable=self.role_var,
            values=[label for label, _ in ROLE_OPTIONS],
            state="readonly",
            font=("Microsoft YaHei", 11),
        )
        role_box.pack(fill="x", padx=24, ipady=3)

        login_button = tk.Button(
            card,
            text="登 录",
            bg="#FF6B35",
            fg="white",
            activebackground="#E85A28",
            activeforeground="white",
            relief="flat",
            bd=0,
            font=("Microsoft YaHei", 12, "bold"),
            command=self._login,
        )
        login_button.pack(fill="x", padx=24, pady=(18, 8), ipady=7)

        tk.Button(
            card,
            text="注册顾客账号",
            bg="white",
            fg="#FF6B35",
            activeforeground="#E85A28",
            relief="flat",
            bd=0,
            font=("Microsoft YaHei", 10, "bold"),
            command=self._open_register,
        ).pack(pady=(0, 16))

        self.bind("<Return>", lambda _event: self._login())

        hint = tk.Frame(self, bg="#FFF7F2")
        hint.pack(fill="x", padx=32, pady=18)
        tk.Label(
            hint,
            text="演示账号（密码均为 123456）",
            bg="#FFF7F2",
            fg="#6B7280",
            font=("Microsoft YaHei", 9, "bold"),
        ).pack(anchor="w")
        tk.Label(
            hint,
            text="customer 顾客 · merchant 商家 · courier 配送员 · admin 管理员 · demo 全角色",
            bg="#FFF7F2",
            fg="#9CA3AF",
            font=("Microsoft YaHei", 8),
            wraplength=390,
            justify="left",
        ).pack(anchor="w", pady=(3, 0))

    def _field(
        self,
        parent: tk.Frame,
        label: str,
        variable: tk.StringVar,
        show: str | None,
    ) -> None:
        tk.Label(
            parent,
            text=label,
            bg="white",
            fg="#374151",
            font=("Microsoft YaHei", 10, "bold"),
        ).pack(anchor="w", padx=24, pady=(8, 4))
        entry = tk.Entry(
            parent,
            textvariable=variable,
            show=show or "",
            font=("Microsoft YaHei", 11),
            relief="flat",
            bg="#F3F4F6",
            fg="#1F2937",
            insertbackground="#1F2937",
        )
        entry.pack(fill="x", padx=24, ipady=7)

    def _selected_role(self) -> str:
        label = self.role_var.get()
        for option_label, code in ROLE_OPTIONS:
            if option_label == label:
                return code
        return RoleCode.CUSTOMER.value

    def _login(self) -> None:
        try:
            user = self.auth.login(
                self.username_var.get(),
                self.password_var.get(),
                self._selected_role(),
            )
        except AuthError as exc:
            messagebox.showerror("登录失败", str(exc), parent=self)
            return

        role_code = self._selected_role()
        self.destroy()
        from app.ui.main_window import MainWindow

        MainWindow(self.db, user, role_code).mainloop()

    def _open_register(self) -> None:
        RegisterDialog(self, self.auth)


class RegisterDialog(tk.Toplevel):
    """A small modal dialog for customer self-registration."""

    def __init__(self, parent: tk.Tk, auth: AuthService) -> None:
        super().__init__(parent)
        self.auth = auth
        self.title("注册顾客账号")
        self.geometry("380x430")
        self.resizable(False, False)
        self.configure(bg="white")
        self.transient(parent)
        self.grab_set()
        self._build()

    def _build(self) -> None:
        tk.Label(
            self,
            text="注册顾客账号",
            bg="white",
            fg="#1F2937",
            font=("Microsoft YaHei", 16, "bold"),
        ).pack(anchor="w", padx=24, pady=(20, 4))
        tk.Label(
            self,
            text="注册后默认获得“顾客”角色。",
            bg="white",
            fg="#6B7280",
            font=("Microsoft YaHei", 9),
        ).pack(anchor="w", padx=24, pady=(0, 12))

        self.username_var = tk.StringVar()
        self.phone_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.confirm_var = tk.StringVar()
        for label, variable, show in (
            ("用户名", self.username_var, None),
            ("手机号", self.phone_var, None),
            ("密码", self.password_var, "*"),
            ("确认密码", self.confirm_var, "*"),
        ):
            tk.Label(
                self,
                text=label,
                bg="white",
                fg="#374151",
                font=("Microsoft YaHei", 10, "bold"),
            ).pack(anchor="w", padx=24, pady=(7, 3))
            tk.Entry(
                self,
                textvariable=variable,
                show=show or "",
                font=("Microsoft YaHei", 10),
                relief="flat",
                bg="#F3F4F6",
            ).pack(fill="x", padx=24, ipady=6)

        tk.Button(
            self,
            text="提交注册",
            bg="#FF6B35",
            fg="white",
            activebackground="#E85A28",
            activeforeground="white",
            relief="flat",
            bd=0,
            font=("Microsoft YaHei", 11, "bold"),
            command=self._submit,
        ).pack(fill="x", padx=24, pady=(18, 8), ipady=6)

    def _submit(self) -> None:
        try:
            self.auth.register_customer(
                self.username_var.get(),
                self.phone_var.get(),
                self.password_var.get(),
                self.confirm_var.get(),
            )
        except (AuthError, ValueError) as exc:
            messagebox.showerror("注册失败", str(exc), parent=self)
            return
        messagebox.showinfo("注册成功", "账号已创建，请返回登录。", parent=self)
        self.destroy()

