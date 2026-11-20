"""Order, merchant, courier and admin pages for the Lab 3 prototype."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from app.services.order_service import AfterSalesView, OrderError, OrderView
from app.ui.customer_views import BG, CARD, MUTED, ORANGE, TEXT, button, card, label

GREEN = "#16A085"
RED = "#DC2626"
BLUE = "#2F6BFF"


class OrderDetailDialog(tk.Toplevel):
    """Read-only order details with item snapshots and address."""

    def __init__(self, parent: tk.Misc, order: OrderView) -> None:
        super().__init__(parent)
        self.title(f"订单详情 · {order.order_no}")
        self.geometry("620x560")
        self.configure(bg=BG)
        self.transient(parent)

        label(self, f"订单 {order.order_no}", 16, True).pack(
            fill="x", padx=18, pady=(16, 2)
        )
        label(
            self,
            f"{order.store_name} · {order.status} · 下单时间 {order.created_at}",
            10,
            fg=MUTED,
        ).pack(fill="x", padx=18, pady=(0, 8))

        info = card(self)
        info.pack(fill="x", padx=18)
        label(info, "收货地址", 9, True, bg=CARD).pack(anchor="w", padx=12, pady=(8, 2))
        tk.Label(
            info,
            text=order.address_snapshot,
            bg=CARD,
            fg=TEXT,
            justify="left",
            anchor="w",
            font=("Microsoft YaHei", 10),
        ).pack(fill="x", padx=12, pady=(0, 8))

        item_card = card(self)
        item_card.pack(fill="both", expand=True, padx=18, pady=(10, 0))
        tree = ttk.Treeview(
            item_card,
            columns=("dish", "spec", "price", "qty", "subtotal"),
            show="headings",
            height=7,
        )
        for column, title, width in (
            ("dish", "菜品", 180),
            ("spec", "规格", 110),
            ("price", "单价", 90),
            ("qty", "数量", 70),
            ("subtotal", "小计", 100),
        ):
            tree.heading(column, text=title)
            tree.column(column, width=width, anchor="w")
        for item in order.items:
            tree.insert(
                "",
                "end",
                values=(
                    item.dish_name,
                    item.spec_name,
                    f"¥{item.unit_price:.2f}",
                    item.quantity,
                    f"¥{item.subtotal:.2f}",
                ),
            )
        tree.pack(fill="both", expand=True, padx=8, pady=8)

        summary = card(self)
        summary.pack(fill="x", padx=18, pady=(10, 0))
        for text in (
            f"菜品小计：¥{order.items_amount:.2f}",
            f"打包费：¥{order.packaging_fee:.2f}    配送费：¥{order.delivery_fee:.2f}",
            f"合计：¥{order.total_amount:.2f}",
            f"配送状态：{order.delivery_status or '未开始'}"
            + (f"    配送员：{order.courier_name}" if order.courier_name else ""),
        ):
            label(summary, text, 10, fg=MUTED, bg=CARD).pack(
                fill="x", padx=12, pady=2
            )
        button(self, "关闭", self.destroy, bg="#374151").pack(
            anchor="e", padx=18, pady=12
        )


class CustomerOrdersFrame(tk.Frame):
    """Customer order list and actions."""

    def __init__(self, parent: tk.Misc, app, after_sales_mode: bool = False) -> None:
        super().__init__(parent, bg=BG)
        self.app = app
        self.orders = app.orders
        self.customer_id = app.user.id
        self.after_sales_mode = after_sales_mode
        self.order_map: dict[str, OrderView] = {}
        self._build()
        self._load()

    def _build(self) -> None:
        head = tk.Frame(self, bg=BG)
        head.pack(fill="x")
        title = "售后申请" if self.after_sales_mode else "我的订单"
        label(head, title, 20, True).pack(side="left")
        button(head, "刷新", self._load, bg="#374151").pack(side="right")
        label(
            self,
            "选择订单后可支付、取消或申请售后。",
            10,
            fg=MUTED,
        ).pack(fill="x", pady=(2, 10))

        list_card = card(self)
        list_card.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(
            list_card,
            columns=("no", "store", "status", "amount", "time"),
            show="headings",
            height=12,
        )
        for column, title, width in (
            ("no", "订单号", 245),
            ("store", "店铺", 150),
            ("status", "状态", 100),
            ("amount", "金额", 100),
            ("time", "下单时间", 170),
        ):
            self.tree.heading(column, text=title)
            self.tree.column(column, width=width, anchor="w")
        self.tree.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
        scroll = ttk.Scrollbar(list_card, orient="vertical", command=self.tree.yview)
        scroll.pack(side="right", fill="y", pady=10, padx=(0, 8))
        self.tree.configure(yscrollcommand=scroll.set)

        actions = tk.Frame(self, bg=BG)
        actions.pack(fill="x", pady=(10, 0))
        self.pay_button = None
        self.cancel_button = None
        if not self.after_sales_mode:
            self.pay_button = button(actions, "模拟支付", self._pay)
            self.pay_button.config(state="disabled")
            self.pay_button.pack(side="left")
            self.cancel_button = button(actions, "取消订单", self._cancel, bg=RED)
            self.cancel_button.config(state="disabled")
            self.cancel_button.pack(side="left", padx=8)
        self.after_button = button(actions, "申请售后", self._after_sales, bg=BLUE)
        self.after_button.config(state="disabled")
        self.after_button.pack(side="left")
        self.detail_button = button(actions, "订单详情", self._detail, bg="#374151")
        self.detail_button.config(state="disabled")
        self.detail_button.pack(side="left", padx=8)
        self.tree.bind("<<TreeviewSelect>>", self._update_actions)
        self.status_var = tk.StringVar()
        tk.Label(
            self, textvariable=self.status_var, bg=BG, fg=MUTED,
            font=("Microsoft YaHei", 9), anchor="w",
        ).pack(fill="x", pady=(6, 0))

    def _load(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.order_map.clear()
        orders = self.app.orders.list_customer_orders(self.customer_id)
        if self.after_sales_mode:
            orders = [order for order in orders if order.status == "已完成"]
        for order in orders:
            item_id = str(order.id)
            self.order_map[item_id] = order
            self.tree.insert(
                "",
                "end",
                iid=item_id,
                values=(
                    order.order_no,
                    order.store_name,
                    order.status,
                    f"¥{order.total_amount:.2f}",
                    order.created_at,
                ),
            )
        self.status_var.set(f"共 {len(orders)} 笔订单")
        self._update_actions()

    def _update_actions(self, _event=None) -> None:
        order = None
        selection = self.tree.selection()
        if selection:
            order = self.order_map.get(selection[0])
        self.detail_button.config(state="normal" if order else "disabled")
        self.after_button.config(
            state="normal" if order and order.status == "已完成" else "disabled"
        )
        if self.pay_button is not None:
            self.pay_button.config(
                state="normal" if order and order.status == "待支付" else "disabled"
            )
        if self.cancel_button is not None:
            self.cancel_button.config(
                state="normal"
                if order and order.status in {"待支付", "待接单"}
                else "disabled"
            )

    def _selected(self) -> OrderView | None:
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("提示", "请先选择一笔订单", parent=self)
            return None
        return self.order_map.get(selection[0])

    def _pay(self) -> None:
        order = self._selected()
        if order is None:
            return
        try:
            self.app.orders.pay_order(self.customer_id, order.id)
        except OrderError as exc:
            messagebox.showerror("支付失败", str(exc), parent=self)
            return
        self._load()
        messagebox.showinfo("支付成功", "已模拟支付，订单等待商家接单。", parent=self)

    def _cancel(self) -> None:
        order = self._selected()
        if order is None:
            return
        if not messagebox.askyesno("取消订单", "确定取消这笔订单吗？", parent=self):
            return
        try:
            self.app.orders.cancel_order(self.customer_id, order.id)
        except OrderError as exc:
            messagebox.showerror("取消失败", str(exc), parent=self)
            return
        self._load()

    def _after_sales(self) -> None:
        order = self._selected()
        if order is None:
            return
        reason = simpledialog.askstring(
            "申请售后", "请填写售后原因：", parent=self
        )
        if not reason:
            return
        try:
            self.app.orders.request_after_sales(self.customer_id, order.id, reason)
        except OrderError as exc:
            messagebox.showerror("申请失败", str(exc), parent=self)
            return
        self._load()
        messagebox.showinfo("申请成功", "售后单已提交，等待平台处理。", parent=self)

    def _detail(self) -> None:
        order = self._selected()
        if order is None:
            return
        detail = self.app.orders.get_order(order.id)
        if detail:
            OrderDetailDialog(self, detail)


class MerchantOrdersFrame(tk.Frame):
    """Merchant order processing page."""

    def __init__(self, parent: tk.Misc, app) -> None:
        super().__init__(parent, bg=BG)
        self.app = app
        self.orders = app.orders
        self.merchant_id = app.user.id
        self.order_map: dict[str, OrderView] = {}
        self._build()
        self._load()

    def _build(self) -> None:
        head = tk.Frame(self, bg=BG)
        head.pack(fill="x")
        label(head, "商家订单处理", 20, True).pack(side="left")
        button(head, "刷新", self._load, bg="#374151").pack(side="right")
        label(self, "接单、拒单或确认出餐。", 10, fg=MUTED).pack(fill="x", pady=(2, 10))

        list_card = card(self)
        list_card.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(
            list_card,
            columns=("no", "customer", "status", "amount", "address"),
            show="headings",
            height=12,
        )
        for column, title, width in (
            ("no", "订单号", 255),
            ("customer", "顾客", 90),
            ("status", "状态", 90),
            ("amount", "金额", 80),
            ("address", "收货地址", 305),
        ):
            self.tree.heading(column, text=title)
            self.tree.column(column, width=width, anchor="w")
        self.tree.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
        scroll = ttk.Scrollbar(list_card, orient="vertical", command=self.tree.yview)
        scroll.pack(side="right", fill="y", pady=10, padx=(0, 8))
        self.tree.configure(yscrollcommand=scroll.set)

        actions = tk.Frame(self, bg=BG)
        actions.pack(fill="x", pady=(10, 0))
        self.accept_button = button(actions, "接单", self._accept)
        self.accept_button.config(state="disabled")
        self.accept_button.pack(side="left")
        self.reject_button = button(actions, "拒单", self._reject, bg=RED)
        self.reject_button.config(state="disabled")
        self.reject_button.pack(side="left", padx=8)
        self.prepare_button = button(actions, "确认出餐", self._prepare, bg=BLUE)
        self.prepare_button.config(state="disabled")
        self.prepare_button.pack(side="left")
        self.detail_button = button(actions, "订单详情", self._detail, bg="#374151")
        self.detail_button.config(state="disabled")
        self.detail_button.pack(side="left", padx=8)
        self.tree.bind("<<TreeviewSelect>>", self._update_actions)
        self.status_var = tk.StringVar()
        tk.Label(
            self, textvariable=self.status_var, bg=BG, fg=MUTED,
            font=("Microsoft YaHei", 9), anchor="w",
        ).pack(fill="x", pady=(6, 0))

    def _load(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.order_map.clear()
        orders = self.orders.merchant_orders(self.merchant_id)
        for order in orders:
            item_id = str(order.id)
            self.order_map[item_id] = order
            self.tree.insert(
                "",
                "end",
                iid=item_id,
                values=(
                    order.order_no,
                    order.customer_name,
                    order.status,
                    f"¥{order.total_amount:.2f}",
                    order.address_snapshot.replace("\n", " "),
                ),
            )
        self.status_var.set(f"共 {len(orders)} 笔订单")
        self._update_actions()

    def _update_actions(self, _event=None) -> None:
        order = None
        selection = self.tree.selection()
        if selection:
            order = self.order_map.get(selection[0])
        self.detail_button.config(state="normal" if order else "disabled")
        self.accept_button.config(
            state="normal" if order and order.status == "待接单" else "disabled"
        )
        self.reject_button.config(
            state="normal" if order and order.status == "待接单" else "disabled"
        )
        self.prepare_button.config(
            state="normal" if order and order.status == "备餐中" else "disabled"
        )

    def _selected(self) -> OrderView | None:
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("提示", "请先选择一笔订单", parent=self)
            return None
        return self.order_map.get(selection[0])

    def _accept(self) -> None:
        order = self._selected()
        if order is None:
            return
        try:
            self.orders.accept_order(self.merchant_id, order.id)
        except OrderError as exc:
            messagebox.showerror("操作失败", str(exc), parent=self)
            return
        self._load()

    def _reject(self) -> None:
        order = self._selected()
        if order is None:
            return
        reason = simpledialog.askstring("拒单", "请填写拒单原因：", parent=self)
        if not reason:
            return
        try:
            self.orders.reject_order(self.merchant_id, order.id, reason)
        except OrderError as exc:
            messagebox.showerror("操作失败", str(exc), parent=self)
            return
        self._load()

    def _prepare(self) -> None:
        order = self._selected()
        if order is None:
            return
        try:
            self.orders.prepare_order(self.merchant_id, order.id)
        except OrderError as exc:
            messagebox.showerror("操作失败", str(exc), parent=self)
            return
        self._load()

    def _detail(self) -> None:
        order = self._selected()
        if order is None:
            return
        detail = self.orders.get_order(order.id)
        if detail:
            OrderDetailDialog(self, detail)


class MerchantStockFrame(tk.Frame):
    """Merchant stock and sold-out management."""

    def __init__(self, parent: tk.Misc, app) -> None:
        super().__init__(parent, bg=BG)
        self.app = app
        self.orders = app.orders
        self.merchant_id = app.user.id
        self.rows: dict[str, object] = {}
        self._build()
        self._load()

    def _build(self) -> None:
        head = tk.Frame(self, bg=BG)
        head.pack(fill="x")
        label(head, "菜品与库存", 20, True).pack(side="left")
        button(head, "刷新", self._load, bg="#374151").pack(side="right")
        label(self, "库存为 0 时 SKU 自动变为售罄。", 10, fg=MUTED).pack(
            fill="x", pady=(2, 10)
        )

        list_card = card(self)
        list_card.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(
            list_card,
            columns=("store", "dish", "spec", "price", "stock", "status"),
            show="headings",
            height=12,
        )
        for column, title, width in (
            ("store", "店铺", 130),
            ("dish", "菜品", 180),
            ("spec", "规格", 100),
            ("price", "价格", 90),
            ("stock", "库存", 90),
            ("status", "状态", 90),
        ):
            self.tree.heading(column, text=title)
            self.tree.column(column, width=width, anchor="w")
        self.tree.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
        scroll = ttk.Scrollbar(list_card, orient="vertical", command=self.tree.yview)
        scroll.pack(side="right", fill="y", pady=10, padx=(0, 8))
        self.tree.configure(yscrollcommand=scroll.set)

        actions = tk.Frame(self, bg=BG)
        actions.pack(fill="x", pady=(10, 0))
        label(actions, "新库存", 10).pack(side="left")
        self.stock_var = tk.IntVar(value=0)
        tk.Spinbox(
            actions,
            from_=0,
            to=9999,
            textvariable=self.stock_var,
            width=6,
            font=("Microsoft YaHei", 10),
        ).pack(side="left", padx=(6, 10))
        button(actions, "更新库存", self._update, bg=BLUE).pack(side="left")
        self.status_var = tk.StringVar()
        tk.Label(
            self, textvariable=self.status_var, bg=BG, fg=MUTED,
            font=("Microsoft YaHei", 9), anchor="w",
        ).pack(fill="x", pady=(6, 0))

    def _load(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.rows.clear()
        rows = self.orders.merchant_stock(self.merchant_id)
        for row in rows:
            item_id = str(row["sku_id"])
            self.rows[item_id] = row
            self.tree.insert(
                "",
                "end",
                iid=item_id,
                values=(
                    row["store_name"],
                    row["dish_name"],
                    row["spec_name"],
                    f"¥{row['price']:.2f}",
                    "无限" if row["unlimited"] else row["stock"],
                    row["status"],
                ),
            )
        self.status_var.set(f"共 {len(rows)} 个 SKU")

    def _update(self) -> None:
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("提示", "请先选择一个 SKU", parent=self)
            return
        try:
            stock = int(self.stock_var.get())
            self.orders.update_stock(self.merchant_id, int(selection[0]), stock)
        except (OrderError, ValueError) as exc:
            messagebox.showerror("更新失败", str(exc), parent=self)
            return
        self._load()


class CourierFrame(tk.Frame):
    """Delivery pool and current tasks for a courier."""

    def __init__(self, parent: tk.Misc, app) -> None:
        super().__init__(parent, bg=BG)
        self.app = app
        self.orders = app.orders
        self.courier_id = app.user.id
        self.pool_map: dict[str, OrderView] = {}
        self.task_map: dict[str, OrderView] = {}
        self._build()
        self._load()

    def _build(self) -> None:
        label(self, "配送工作台", 20, True).pack(fill="x")
        label(self, "先抢单，再确认取餐、送达；异常及时上报。", 10, fg=MUTED).pack(
            fill="x", pady=(2, 10)
        )
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True)

        pool_tab = tk.Frame(notebook, bg=BG)
        task_tab = tk.Frame(notebook, bg=BG)
        notebook.add(pool_tab, text="可抢单")
        notebook.add(task_tab, text="我的配送")

        self.pool_tree = self._tree(
            pool_tab,
            ("no", "store", "address", "amount"),
            ("订单号", "店铺", "收货地址", "金额"),
            (250, 120, 350, 80),
        )
        button(pool_tab, "抢单", self._grab).pack(anchor="w", pady=(8, 0))

        self.task_tree = self._tree(
            task_tab,
            ("no", "store", "status", "address"),
            ("订单号", "店铺", "状态", "收货地址"),
            (250, 120, 90, 340),
        )
        actions = tk.Frame(task_tab, bg=BG)
        actions.pack(fill="x", pady=(8, 0))
        button(actions, "确认取餐", self._pickup).pack(side="left")
        button(actions, "确认送达", self._deliver, bg=GREEN).pack(side="left", padx=8)
        button(actions, "上报异常", self._exception, bg=RED).pack(side="left")
        self.status_var = tk.StringVar()
        tk.Label(
            self, textvariable=self.status_var, bg=BG, fg=MUTED,
            font=("Microsoft YaHei", 9), anchor="w",
        ).pack(fill="x", pady=(6, 0))

    @staticmethod
    def _tree(parent, columns, headings, widths) -> ttk.Treeview:
        frame = card(parent)
        frame.pack(fill="both", expand=True, pady=(8, 0))
        tree = ttk.Treeview(frame, columns=columns, show="headings", height=8)
        for column, title, width in zip(columns, headings, widths):
            tree.heading(column, text=title)
            tree.column(column, width=width, anchor="w")
        tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        scroll.pack(side="right", fill="y", pady=8, padx=(0, 6))
        tree.configure(yscrollcommand=scroll.set)
        return tree

    def _load(self) -> None:
        for tree in (self.pool_tree, self.task_tree):
            for item in tree.get_children():
                tree.delete(item)
        self.pool_map.clear()
        self.task_map.clear()
        pool = self.orders.delivery_pool()
        for order in pool:
            item_id = str(order.id)
            self.pool_map[item_id] = order
            self.pool_tree.insert(
                "",
                "end",
                iid=item_id,
                values=(
                    order.order_no,
                    order.store_name,
                    order.address_snapshot.replace("\n", " "),
                    f"¥{order.total_amount:.2f}",
                ),
            )
        tasks = self.orders.courier_orders(self.courier_id)
        for order in tasks:
            item_id = str(order.id)
            self.task_map[item_id] = order
            self.task_tree.insert(
                "",
                "end",
                iid=item_id,
                values=(
                    order.order_no,
                    order.store_name,
                    order.status,
                    order.address_snapshot.replace("\n", " "),
                ),
            )
        self.status_var.set(f"可抢单 {len(pool)} 笔，我的配送 {len(tasks)} 笔")

    def _grab(self) -> None:
        selection = self.pool_tree.selection()
        if not selection:
            messagebox.showinfo("提示", "请先选择一笔配送单", parent=self)
            return
        try:
            self.orders.grab_delivery(self.courier_id, int(selection[0]))
        except OrderError as exc:
            messagebox.showerror("抢单失败", str(exc), parent=self)
            return
        self._load()

    def _task(self) -> OrderView | None:
        selection = self.task_tree.selection()
        if not selection:
            messagebox.showinfo("提示", "请先选择一笔配送任务", parent=self)
            return None
        return self.task_map.get(selection[0])

    def _pickup(self) -> None:
        order = self._task()
        if order is None:
            return
        try:
            self.orders.pickup_order(self.courier_id, order.id)
        except OrderError as exc:
            messagebox.showerror("操作失败", str(exc), parent=self)
            return
        self._load()

    def _deliver(self) -> None:
        order = self._task()
        if order is None:
            return
        try:
            self.orders.deliver_order(self.courier_id, order.id)
        except OrderError as exc:
            messagebox.showerror("操作失败", str(exc), parent=self)
            return
        self._load()

    def _exception(self) -> None:
        order = self._task()
        if order is None:
            return
        reason = simpledialog.askstring("上报异常", "请填写异常原因：", parent=self)
        if not reason:
            return
        try:
            self.orders.report_exception(self.courier_id, order.id, reason)
        except OrderError as exc:
            messagebox.showerror("上报失败", str(exc), parent=self)
            return
        self._load()


class AdminFrame(tk.Frame):
    """Admin audit, users, arbitration, exceptions and logs."""

    def __init__(self, parent: tk.Misc, app, initial_tab: int = 0) -> None:
        super().__init__(parent, bg=BG)
        self.app = app
        self.orders = app.orders
        self.admin_id = app.user.id
        self.store_map: dict[str, object] = {}
        self.user_map: dict[str, object] = {}
        self.case_map: dict[str, AfterSalesView] = {}
        self.exception_map: dict[str, OrderView] = {}
        self._build()
        self._load()
        self.notebook.select(initial_tab)

    def _build(self) -> None:
        label(self, "平台管理后台", 20, True).pack(fill="x")
        label(self, "店铺审核、用户封禁、售后/配送仲裁、统计与日志。", 10, fg=MUTED).pack(
            fill="x", pady=(2, 10)
        )
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True)
        self.notebook = notebook

        self.store_tab = tk.Frame(notebook, bg=BG)
        self.user_tab = tk.Frame(notebook, bg=BG)
        self.case_tab = tk.Frame(notebook, bg=BG)
        self.exception_tab = tk.Frame(notebook, bg=BG)
        self.stats_tab = tk.Frame(notebook, bg=BG)
        notebook.add(self.store_tab, text="店铺审核")
        notebook.add(self.user_tab, text="用户管理")
        notebook.add(self.case_tab, text="售后仲裁")
        notebook.add(self.exception_tab, text="配送异常")
        notebook.add(self.stats_tab, text="统计日志")

        self.store_tree = self._tree(
            self.store_tab,
            ("id", "name", "category", "address"),
            ("ID", "店铺", "品类", "地址"),
            (60, 180, 120, 380),
        )
        store_actions = tk.Frame(self.store_tab, bg=BG)
        store_actions.pack(fill="x", pady=(8, 0))
        button(store_actions, "通过", lambda: self._audit(True)).pack(side="left")
        button(store_actions, "驳回", lambda: self._audit(False), bg=RED).pack(
            side="left", padx=8
        )

        self.user_tree = self._tree(
            self.user_tab,
            ("id", "username", "phone", "status"),
            ("ID", "用户名", "手机号", "状态"),
            (70, 180, 180, 140),
        )
        user_actions = tk.Frame(self.user_tab, bg=BG)
        user_actions.pack(fill="x", pady=(8, 0))
        button(user_actions, "封禁", lambda: self._set_user(False), bg=RED).pack(
            side="left"
        )
        button(user_actions, "解封", lambda: self._set_user(True), bg=GREEN).pack(
            side="left", padx=8
        )

        self.case_tree = self._tree(
            self.case_tab,
            ("id", "order", "customer", "store", "reason", "status"),
            ("ID", "订单", "顾客", "店铺", "原因", "状态"),
            (50, 220, 90, 120, 210, 80),
        )
        case_actions = tk.Frame(self.case_tab, bg=BG)
        case_actions.pack(fill="x", pady=(8, 0))
        button(case_actions, "同意退款", lambda: self._review_case(True), bg=GREEN).pack(
            side="left"
        )
        button(case_actions, "驳回", lambda: self._review_case(False), bg=RED).pack(
            side="left", padx=8
        )

        self.exception_tree = self._tree(
            self.exception_tab,
            ("id", "order", "store", "customer", "address"),
            ("ID", "订单", "店铺", "顾客", "地址"),
            (60, 200, 140, 100, 300),
        )
        exception_actions = tk.Frame(self.exception_tab, bg=BG)
        exception_actions.pack(fill="x", pady=(8, 0))
        button(
            exception_actions,
            "顾客责任（不退款）",
            lambda: self._resolve_exception(True),
            bg="#374151",
        ).pack(side="left")
        button(
            exception_actions,
            "平台退款",
            lambda: self._resolve_exception(False),
            bg=GREEN,
        ).pack(side="left", padx=8)

        self.stats_label = label(self.stats_tab, "", 11, True, bg=BG)
        self.stats_label.pack(fill="x", pady=(8, 4))
        self.log_tree = self._tree(
            self.stats_tab,
            ("time", "operator", "role", "action", "object", "after"),
            ("时间", "操作者", "角色", "动作", "对象", "变更后"),
            (170, 90, 80, 150, 120, 100),
        )

        bottom = tk.Frame(self, bg=BG)
        bottom.pack(fill="x", pady=(8, 0))
        button(bottom, "刷新全部", self._load, bg="#374151").pack(side="right")
        self.status_var = tk.StringVar()
        tk.Label(
            self, textvariable=self.status_var, bg=BG, fg=MUTED,
            font=("Microsoft YaHei", 9), anchor="w",
        ).pack(fill="x", pady=(4, 0))

    @staticmethod
    def _tree(parent, columns, headings, widths) -> ttk.Treeview:
        frame = card(parent)
        frame.pack(fill="both", expand=True, pady=(8, 0))
        tree = ttk.Treeview(frame, columns=columns, show="headings", height=8)
        for column, title, width in zip(columns, headings, widths):
            tree.heading(column, text=title)
            tree.column(column, width=width, anchor="w")
        tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        scroll.pack(side="right", fill="y", pady=8, padx=(0, 6))
        tree.configure(yscrollcommand=scroll.set)
        return tree

    def _load(self) -> None:
        for tree in (
            self.store_tree,
            self.user_tree,
            self.case_tree,
            self.exception_tree,
            self.log_tree,
        ):
            for item in tree.get_children():
                tree.delete(item)
        self.store_map.clear()
        self.user_map.clear()
        self.case_map.clear()
        self.exception_map.clear()

        for row in self.orders.pending_stores():
            item_id = str(row["id"])
            self.store_map[item_id] = row
            self.store_tree.insert(
                "",
                "end",
                iid=item_id,
                values=(row["id"], row["name"], row["category"], row["address"]),
            )
        for row in self.orders.list_users():
            item_id = str(row["id"])
            self.user_map[item_id] = row
            self.user_tree.insert(
                "",
                "end",
                iid=item_id,
                values=(row["id"], row["username"], row["phone"], row["status"]),
            )
        for case in self.orders.after_sales_list():
            item_id = str(case.id)
            self.case_map[item_id] = case
            self.case_tree.insert(
                "",
                "end",
                iid=item_id,
                values=(
                    case.id,
                    case.order_no,
                    case.customer_name,
                    case.store_name,
                    case.reason,
                    case.status,
                ),
            )
        for order in self.orders.delivery_exceptions():
            item_id = str(order.id)
            self.exception_map[item_id] = order
            self.exception_tree.insert(
                "",
                "end",
                iid=item_id,
                values=(
                    order.id,
                    order.order_no,
                    order.store_name,
                    order.customer_name,
                    order.address_snapshot.replace("\n", " "),
                ),
            )
        stats = self.orders.stats()
        self.stats_label.config(
            text=(
                f"订单 {stats['orders']} 笔 · 营业额 ¥{stats['revenue']:.2f} · "
                f"退款 ¥{stats['refunds']:.2f} · 待审核店铺 {stats['pending_stores']} · "
                f"待处理售后 {stats['after_sales']} · 配送异常 {stats['delivery_exceptions']}"
            )
        )
        for log in self.orders.operation_logs():
            self.log_tree.insert(
                "",
                "end",
                values=(
                    log["created_at"],
                    log["operator_id"],
                    log["role"],
                    log["action"],
                    f"{log['object_type']}#{log['object_id']}",
                    log["after_status"],
                ),
            )
        self.status_var.set("数据已刷新")

    def _selected_id(self, tree: ttk.Treeview, mapping: dict, prompt: str) -> str | None:
        selection = tree.selection()
        if not selection:
            messagebox.showinfo("提示", prompt, parent=self)
            return None
        return selection[0] if selection[0] in mapping else None

    def _audit(self, approve: bool) -> None:
        store_id = self._selected_id(self.store_tree, self.store_map, "请先选择一家店铺")
        if store_id is None:
            return
        try:
            self.orders.audit_store(self.admin_id, int(store_id), approve)
        except OrderError as exc:
            messagebox.showerror("操作失败", str(exc), parent=self)
            return
        self._load()

    def _set_user(self, enable: bool) -> None:
        user_id = self._selected_id(self.user_tree, self.user_map, "请先选择一个用户")
        if user_id is None:
            return
        try:
            self.orders.set_user_status(self.admin_id, int(user_id), enable)
        except OrderError as exc:
            messagebox.showerror("操作失败", str(exc), parent=self)
            return
        self._load()

    def _review_case(self, approve: bool) -> None:
        case_id = self._selected_id(self.case_tree, self.case_map, "请先选择一条售后单")
        if case_id is None:
            return
        try:
            self.orders.review_after_sales(self.admin_id, int(case_id), approve)
        except OrderError as exc:
            messagebox.showerror("操作失败", str(exc), parent=self)
            return
        self._load()

    def _resolve_exception(self, customer_responsible: bool) -> None:
        order_id = self._selected_id(
            self.exception_tree, self.exception_map, "请先选择一条配送异常订单"
        )
        if order_id is None:
            return
        try:
            self.orders.resolve_exception(
                self.admin_id, int(order_id), customer_responsible
            )
        except OrderError as exc:
            messagebox.showerror("操作失败", str(exc), parent=self)
            return
        self._load()

