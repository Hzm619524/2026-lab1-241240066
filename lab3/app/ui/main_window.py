"""Role-aware main window placeholder for the first implementation stage."""

from __future__ import annotations

import tkinter as tk

from app.db import Database
from app.enums import ROLE_LABELS
from app.models import User

ROLE_COLORS = {
    "customer": "#FF6B35",
    "merchant": "#2F6BFF",
    "courier": "#16A085",
    "admin": "#374151",
}

ROLE_MENUS = {
    "customer": ["店铺浏览", "购物车", "我的订单", "售后申请"],
    "merchant": ["订单处理", "菜品管理", "库存管理", "店铺设置"],
    "courier": ["配送池", "我的配送", "异常上报"],
    "admin": ["店铺审核", "用户管理", "售后仲裁", "统计报表"],
}


class MainWindow(tk.Tk):
    """A simple shell that proves login and role-based entry work."""

    def __init__(self, db: Database, user: User, role_code: str) -> None:
        super().__init__()
        self.db = db
        self.user = user
        self.role_code = role_code
        self.role_label = ROLE_LABELS.get(role_code, role_code)
        self.color = ROLE_COLORS.get(role_code, "#FF6B35")
        self.title(f"{self.role_label}工作台 · 金陵风味外卖系统")
        self.geometry("1000x650")
        self.minsize(900, 600)
        self.configure(bg="#F5F6FA")
        self._build()

    def _build(self) -> None:
        header = tk.Frame(self, bg=self.color, height=74)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header,
            text="金陵风味 · 外卖点餐与配送系统",
            bg=self.color,
            fg="white",
            font=("Microsoft YaHei", 17, "bold"),
        ).pack(side="left", padx=22)
        tk.Label(
            header,
            text=f"{self.user.display_name}  |  {self.role_label}",
            bg=self.color,
            fg="white",
            font=("Microsoft YaHei", 11),
        ).pack(side="right", padx=22)

        body = tk.Frame(self, bg="#F5F6FA")
        body.pack(fill="both", expand=True)

        sidebar = tk.Frame(body, bg="#111827", width=210)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        self.content_area = tk.Frame(body, bg="#F5F6FA")
        self.content_area.pack(side="left", fill="both", expand=True, padx=28, pady=24)

        self._build_sidebar(sidebar)
        self._build_content()

    def _build_sidebar(self, sidebar: tk.Frame) -> None:
        tk.Label(
            sidebar,
            text="功能导航",
            bg="#111827",
            fg="#9CA3AF",
            font=("Microsoft YaHei", 10),
            anchor="w",
        ).pack(fill="x", padx=20, pady=(24, 10))

        for name in ROLE_MENUS.get(self.role_code, []):
            button = tk.Button(
                sidebar,
                text=name,
                bg="#111827",
                fg="#E5E7EB",
                activebackground="#1F2937",
                activeforeground="white",
                relief="flat",
                bd=0,
                anchor="w",
                padx=20,
                pady=10,
                font=("Microsoft YaHei", 11),
                command=lambda n=name: self._show_placeholder(n),
            )
            button.pack(fill="x", pady=1)

        tk.Frame(sidebar, bg="#111827", height=20).pack(fill="both", expand=True)
        tk.Button(
            sidebar,
            text="退出登录",
            bg="#111827",
            fg="#FCA5A5",
            activebackground="#1F2937",
            activeforeground="white",
            relief="flat",
            bd=0,
            anchor="w",
            padx=20,
            pady=10,
            font=("Microsoft YaHei", 11),
            command=self._logout,
        ).pack(fill="x", pady=(0, 18))

    def _build_content(self) -> None:
        card = tk.Frame(self.content_area, bg="white", highlightthickness=1, highlightbackground="#E5E7EB")
        card.pack(fill="x", pady=(18, 14))

        tk.Label(
            card,
            text=f"你好，{self.user.display_name}",
            bg="white",
            fg="#1F2937",
            font=("Microsoft YaHei", 18, "bold"),
            anchor="w",
        ).pack(fill="x", padx=22, pady=(20, 4))
        tk.Label(
            card,
            text="第一阶段已完成：数据库初始化、演示数据、登录认证、角色校验。",
            bg="white",
            fg="#6B7280",
            font=("Microsoft YaHei", 10),
            anchor="w",
        ).pack(fill="x", padx=22, pady=(0, 18))

        stats = tk.Frame(card, bg="white")
        stats.pack(fill="x", padx=16, pady=(0, 20))
        values = [
            ("店铺", self._count("stores")),
            ("菜品", self._count("dishes")),
            ("SKU", self._count("skus")),
            ("账号", self._count("users")),
        ]
        for index, (label, value) in enumerate(values):
            box = tk.Frame(stats, bg="#F9FAFB", highlightthickness=1, highlightbackground="#E5E7EB")
            box.grid(row=0, column=index, sticky="nsew", padx=6)
            stats.grid_columnconfigure(index, weight=1)
            tk.Label(
                box, text=str(value), bg="#F9FAFB", fg=self.color,
                font=("Microsoft YaHei", 22, "bold"),
            ).pack(pady=(14, 2))
            tk.Label(
                box, text=label, bg="#F9FAFB", fg="#6B7280",
                font=("Microsoft YaHei", 10),
            ).pack(pady=(0, 12))

        self.placeholder = tk.Label(
            self.content_area,
            text="请从左侧选择功能。当前阶段仅提供登录和角色入口，业务页面将在后续阶段实现。",
            bg="#F5F6FA",
            fg="#6B7280",
            font=("Microsoft YaHei", 11),
            anchor="w",
        )
        self.placeholder.pack(fill="x", pady=(8, 0))

    def _count(self, table: str) -> int:
        allowed = {"stores", "dishes", "skus", "users", "orders"}
        if table not in allowed:
            raise ValueError("不允许统计该表")
        row = self.db.query_one(f"SELECT COUNT(*) AS total FROM {table}")
        return int(row["total"]) if row else 0

    def _show_placeholder(self, name: str) -> None:
        self.placeholder.config(text=f"“{name}”页面将在后续阶段实现。")

    def _logout(self) -> None:
        from app.ui.login_window import LoginWindow

        self.destroy()
        LoginWindow(self.db).mainloop()
