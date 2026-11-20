"""Customer store browsing, menu, cart and address pages."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from app.models import Store
from app.services.address_service import AddressError, AddressService
from app.services.cart_service import CartError, CartLine, CartService, CartView
from app.services.catalog_service import CatalogItem, CatalogService
from app.services.order_service import OrderError

BG = "#F5F6FA"
CARD = "#FFFFFF"
TEXT = "#1F2937"
MUTED = "#6B7280"
BORDER = "#E5E7EB"
ORANGE = "#FF6B35"
GREEN = "#16A085"
RED = "#DC2626"


def label(
    parent: tk.Misc,
    text: str,
    size: int = 10,
    bold: bool = False,
    fg: str = TEXT,
    bg: str = BG,
) -> tk.Label:
    """Create a consistently styled label."""
    return tk.Label(
        parent,
        text=text,
        bg=bg,
        fg=fg,
        font=("Microsoft YaHei", size, "bold" if bold else "normal"),
        anchor="w",
    )


def button(
    parent: tk.Misc,
    text: str,
    command,
    bg: str = ORANGE,
    fg: str = "white",
    width: int | None = None,
) -> tk.Button:
    """Create a flat action button."""
    return tk.Button(
        parent,
        text=text,
        command=command,
        bg=bg,
        fg=fg,
        activebackground=bg,
        activeforeground=fg,
        relief="flat",
        bd=0,
        padx=12,
        pady=5,
        width=width or 0,
        font=("Microsoft YaHei", 10, "bold"),
    )


def card(parent: tk.Misc) -> tk.Frame:
    """Create a white card frame."""
    return tk.Frame(
        parent,
        bg=CARD,
        highlightthickness=1,
        highlightbackground=BORDER,
    )


def configure_tree_style() -> None:
    """Configure the shared Treeview look."""
    style = ttk.Style()
    style.configure("Treeview", font=("Microsoft YaHei", 10), rowheight=28)
    style.configure("Treeview.Heading", font=("Microsoft YaHei", 10, "bold"))


class StoreBrowseFrame(tk.Frame):
    """Search and list approved stores."""

    def __init__(self, parent: tk.Misc, app) -> None:
        super().__init__(parent, bg=BG)
        self.app = app
        self.catalog: CatalogService = app.catalog
        self.cart: CartService = app.cart
        self.search_var = tk.StringVar()
        self.only_open_var = tk.BooleanVar(value=False)
        self.stores: dict[str, Store] = {}
        self._build()
        self._load()

    def _build(self) -> None:
        label(self, "店铺浏览", 20, True).pack(fill="x")
        label(self, "选择一家店铺，查看菜单与 SKU。", 10, fg=MUTED).pack(fill="x", pady=(2, 14))

        search_card = card(self)
        search_card.pack(fill="x", pady=(0, 10))
        row = tk.Frame(search_card, bg=CARD)
        row.pack(fill="x", padx=14, pady=12)

        tk.Entry(
            row,
            textvariable=self.search_var,
            font=("Microsoft YaHei", 10),
            bg="#F3F4F6",
            relief="flat",
        ).pack(side="left", fill="x", expand=True, ipady=6)
        button(row, "搜索", self._load).pack(side="left", padx=(8, 0))
        tk.Checkbutton(
            row,
            text="仅看营业中",
            variable=self.only_open_var,
            command=self._load,
            bg=CARD,
            fg=MUTED,
            activebackground=CARD,
            font=("Microsoft YaHei", 9),
        ).pack(side="left", padx=(10, 0))

        list_card = card(self)
        list_card.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(
            list_card,
            columns=("name", "category", "status", "address", "radius"),
            show="headings",
            height=12,
        )
        for column, title, width in (
            ("name", "店铺", 170),
            ("category", "品类", 90),
            ("status", "状态", 80),
            ("address", "地址", 330),
            ("radius", "配送范围", 90),
        ):
            self.tree.heading(column, text=title)
            self.tree.column(column, width=width, anchor="w")
        self.tree.tag_configure("open", foreground=GREEN)
        self.tree.tag_configure("closed", foreground=MUTED)
        self.tree.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
        scroll = ttk.Scrollbar(list_card, orient="vertical", command=self.tree.yview)
        scroll.pack(side="right", fill="y", pady=10, padx=(0, 8))
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.bind("<Double-1>", lambda _event: self._open_selected())

        bottom = tk.Frame(self, bg=BG)
        bottom.pack(fill="x", pady=(10, 0))
        button(bottom, "进入店铺", self._open_selected).pack(side="left")
        button(bottom, "刷新", self._load, bg="#374151").pack(side="left", padx=8)
        self.cart_button = button(
            bottom,
            "购物车 (0)",
            self.app.show_cart,
            bg="#111827",
        )
        self.cart_button.pack(side="right")
        self.status_var = tk.StringVar()
        tk.Label(
            self, textvariable=self.status_var, bg=BG, fg=MUTED,
            font=("Microsoft YaHei", 9), anchor="w",
        ).pack(fill="x", pady=(6, 0))

    def _load(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.stores.clear()
        stores = self.catalog.list_stores(self.search_var.get(), self.only_open_var.get())
        for store in stores:
            item_id = str(store.id)
            self.stores[item_id] = store
            self.tree.insert(
                "",
                "end",
                iid=item_id,
                values=(
                    store.name,
                    store.category,
                    store.business_status,
                    store.address,
                    f"{store.delivery_radius / 1000:.1f} km",
                ),
                tags=("open" if store.business_status == "营业中" else "closed",),
            )
        self.status_var.set(f"共 {len(stores)} 家店铺")
        self._update_cart_button()

    def _update_cart_button(self) -> None:
        count = self.cart.get_cart(self.app.user.id).count
        self.cart_button.config(text=f"购物车 ({count})")

    def _open_selected(self) -> None:
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("提示", "请先选择一家店铺", parent=self)
            return
        self.app.show_store_detail(int(selection[0]))


class StoreDetailFrame(tk.Frame):
    """Show one store's categories, dishes and SKUs."""

    def __init__(self, parent: tk.Misc, app, store_id: int) -> None:
        super().__init__(parent, bg=BG)
        self.app = app
        self.catalog: CatalogService = app.catalog
        self.cart: CartService = app.cart
        self.store_id = store_id
        store, categories, items = self.catalog.store_detail(store_id)
        self.store = store
        self.categories = categories
        self.items = items
        self.category_var = tk.StringVar(value="全部")
        self.qty_var = tk.IntVar(value=1)
        self._filtered: dict[str, CatalogItem] = {}
        if store is None:
            self._build_missing()
            return
        self._build()
        self._load_items()

    def _build_missing(self) -> None:
        label(self, "店铺不存在", 18, True).pack(fill="x", pady=(20, 10))
        button(self, "返回店铺列表", self.app.show_store_browse).pack(anchor="w")

    def _build(self) -> None:
        assert self.store is not None
        top = card(self)
        top.pack(fill="x", pady=(0, 10))

        head = tk.Frame(top, bg=CARD)
        head.pack(fill="x", padx=16, pady=12)
        button(head, "← 返回", self.app.show_store_browse, bg="#374151").pack(side="left")
        label(head, self.store.name, 17, True, bg=CARD).pack(side="left", padx=12)
        status_color = GREEN if self.store.business_status == "营业中" else MUTED
        label(head, self.store.business_status, 10, True, status_color, CARD).pack(side="left")
        self.cart_button = button(head, "购物车", self.app.show_cart, bg="#111827")
        self.cart_button.pack(side="right")

        info = tk.Frame(top, bg=CARD)
        info.pack(fill="x", padx=16, pady=(0, 12))
        label(info, f"{self.store.category} · {self.store.address}", 10, fg=MUTED, bg=CARD).pack(
            side="left"
        )
        label(
            info,
            f"配送范围 {self.store.delivery_radius / 1000:.1f} km",
            9,
            fg=MUTED,
            bg=CARD,
        ).pack(side="right")

        filter_row = tk.Frame(self, bg=BG)
        filter_row.pack(fill="x", pady=(0, 8))
        label(filter_row, "分类", 10, True).pack(side="left")
        values = ["全部"] + [category.name for category in self.categories]
        combo = ttk.Combobox(
            filter_row,
            textvariable=self.category_var,
            values=values,
            state="readonly",
            width=16,
            font=("Microsoft YaHei", 10),
        )
        combo.pack(side="left", padx=(8, 0))
        combo.bind("<<ComboboxSelected>>", lambda _event: self._load_items())
        label(filter_row, "双击或选中后加入购物车", 9, fg=MUTED).pack(side="right")

        list_card = card(self)
        list_card.pack(fill="both", expand=True)
        columns = ("dish", "category", "spec", "price", "stock", "status")
        self.tree = ttk.Treeview(
            list_card, columns=columns, show="headings", height=13
        )
        for column, title, width in (
            ("dish", "菜品", 190),
            ("category", "分类", 90),
            ("spec", "规格", 110),
            ("price", "价格", 80),
            ("stock", "库存", 80),
            ("status", "状态", 80),
        ):
            self.tree.heading(column, text=title)
            self.tree.column(column, width=width, anchor="w")
        self.tree.tag_configure("soldout", foreground=RED)
        self.tree.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
        scroll = ttk.Scrollbar(list_card, orient="vertical", command=self.tree.yview)
        scroll.pack(side="right", fill="y", pady=10, padx=(0, 8))
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.bind("<Double-1>", lambda _event: self._add_selected())

        bottom = tk.Frame(self, bg=BG)
        bottom.pack(fill="x", pady=(10, 0))
        label(bottom, "数量", 10).pack(side="left")
        tk.Spinbox(
            bottom,
            from_=1,
            to=99,
            textvariable=self.qty_var,
            width=4,
            font=("Microsoft YaHei", 10),
        ).pack(side="left", padx=(6, 10))
        state = "normal" if self.store.business_status == "营业中" else "disabled"
        self.add_button = button(bottom, "加入购物车", self._add_selected)
        self.add_button.config(state=state)
        self.add_button.pack(side="left")
        if self.store.business_status != "营业中":
            label(bottom, "店铺休息中，暂时不能加购", 9, fg=RED).pack(side="left", padx=10)
        self.total_var = tk.StringVar(value="")
        tk.Label(
            bottom, textvariable=self.total_var, bg=BG, fg=MUTED,
            font=("Microsoft YaHei", 9),
        ).pack(side="right")
        self._update_cart_button()

    def _load_items(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        self._filtered.clear()
        selected = self.category_var.get()
        for item in self.items:
            if selected != "全部" and item.category_name != selected:
                continue
            item_id = str(item.sku_id)
            self._filtered[item_id] = item
            stock_text = "无限" if item.unlimited else str(item.stock)
            status_text = "售罄" if item.sold_out else "在售"
            self.tree.insert(
                "",
                "end",
                iid=item_id,
                values=(
                    item.dish_name,
                    item.category_name,
                    item.spec_name,
                    f"¥{item.price:.2f}",
                    stock_text,
                    status_text,
                ),
                tags=("soldout",) if item.sold_out else (),
            )
        self.total_var.set(f"共 {len(self._filtered)} 个 SKU")

    def _add_selected(self) -> None:
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("提示", "请先选择一个规格", parent=self)
            return
        item = self._filtered.get(selection[0])
        if item is None:
            return
        if item.sold_out:
            messagebox.showwarning("已售罄", "该规格当前已售罄。", parent=self)
            return
        try:
            quantity = int(self.qty_var.get())
        except (TypeError, ValueError):
            quantity = 1
        try:
            self.cart.add_item(self.app.user.id, item.sku_id, quantity)
        except CartError as exc:
            messagebox.showerror("加入购物车失败", str(exc), parent=self)
            return
        self._update_cart_button()
        messagebox.showinfo(
            "已加入购物车",
            f"{item.dish_name}（{item.spec_name}）× {quantity}",
            parent=self,
        )

    def _update_cart_button(self) -> None:
        count = self.cart.get_cart(self.app.user.id).count
        self.cart_button.config(text=f"购物车 ({count})")


class CartFrame(tk.Frame):
    """Show cart lines, fees and address selection."""

    def __init__(self, parent: tk.Misc, app) -> None:
        super().__init__(parent, bg=BG)
        self.app = app
        self.cart: CartService = app.cart
        self.addresses: AddressService = app.addresses
        self.lines: dict[str, CartLine] = {}
        self.view = CartView()
        self._build()
        self._load()

    def _build(self) -> None:
        head = tk.Frame(self, bg=BG)
        head.pack(fill="x")
        label(head, "购物车", 20, True).pack(side="left")
        button(head, "继续逛店铺", self.app.show_store_browse, bg="#374151").pack(side="right")

        self.store_label = label(self, "", 11, True, ORANGE)
        self.store_label.pack(fill="x", pady=(2, 10))

        list_card = card(self)
        list_card.pack(fill="both", expand=True)
        columns = ("dish", "spec", "price", "qty", "subtotal")
        self.tree = ttk.Treeview(
            list_card, columns=columns, show="headings", height=5
        )
        for column, title, width in (
            ("dish", "菜品", 200),
            ("spec", "规格", 130),
            ("price", "单价", 90),
            ("qty", "数量", 80),
            ("subtotal", "小计", 100),
        ):
            self.tree.heading(column, text=title)
            self.tree.column(column, width=width, anchor="w")
        self.tree.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
        scroll = ttk.Scrollbar(list_card, orient="vertical", command=self.tree.yview)
        scroll.pack(side="right", fill="y", pady=10, padx=(0, 8))
        self.tree.configure(yscrollcommand=scroll.set)

        actions = tk.Frame(self, bg=BG)
        actions.pack(fill="x", pady=(8, 0))
        button(actions, "数量 +1", self._increase).pack(side="left")
        button(actions, "数量 -1", self._decrease, bg="#374151").pack(side="left", padx=8)
        button(actions, "删除", self._remove, bg=RED).pack(side="left")
        button(actions, "清空", self._clear, bg="#9CA3AF").pack(side="left", padx=8)

        address_card = card(self)
        address_card.pack(fill="x", pady=(10, 0))
        address_row = tk.Frame(address_card, bg=CARD)
        address_row.pack(fill="x", padx=14, pady=10)
        self.address_var = tk.StringVar(value="尚未添加收货地址")
        tk.Label(
            address_row,
            textvariable=self.address_var,
            bg=CARD,
            fg=TEXT,
            justify="left",
            anchor="w",
            font=("Microsoft YaHei", 10),
        ).pack(side="left", fill="x", expand=True)
        button(address_row, "管理地址", self._open_address, bg="#374151").pack(side="right")

        summary = card(self)
        summary.pack(fill="x", pady=(10, 0))
        self.items_var = tk.StringVar()
        self.packaging_var = tk.StringVar()
        self.delivery_var = tk.StringVar()
        self.total_var = tk.StringVar()
        for text_var in (
            self.items_var,
            self.packaging_var,
            self.delivery_var,
            self.total_var,
        ):
            row = tk.Frame(summary, bg=CARD)
            row.pack(fill="x", padx=16, pady=2)
            tk.Label(
                row,
                textvariable=text_var,
                bg=CARD,
                fg=MUTED,
                font=("Microsoft YaHei", 10),
                anchor="w",
            ).pack(side="left")

        checkout_row = tk.Frame(summary, bg=CARD)
        checkout_row.pack(fill="x", padx=16, pady=(6, 10))
        label(checkout_row, "订单与支付将在第三部分实现", 9, fg=MUTED, bg=CARD).pack(
            side="left"
        )
        self.checkout_button = button(checkout_row, "去结算", self._checkout, bg=ORANGE)
        self.checkout_button.pack(side="right")

    def _load(self) -> None:
        self.view = self.cart.get_cart(self.app.user.id)
        self.lines.clear()
        for item in self.tree.get_children():
            self.tree.delete(item)
        for line in self.view.lines:
            item_id = str(line.sku_id)
            self.lines[item_id] = line
            self.tree.insert(
                "",
                "end",
                iid=item_id,
                values=(
                    line.dish_name,
                    line.spec_name,
                    f"¥{line.price:.2f}",
                    line.quantity,
                    f"¥{line.subtotal:.2f}",
                ),
            )
        self.store_label.config(
            text=f"{self.view.store_name} · 共 {self.view.count} 件"
            if self.view.lines
            else "购物车还是空的"
        )
        self.items_var.set(f"菜品小计：¥{self.view.items_amount:.2f}")
        self.packaging_var.set(f"打包费：¥{self.view.packaging_fee:.2f}")
        self.delivery_var.set(f"配送费：¥{self.view.delivery_fee:.2f}")
        self.total_var.set(f"合计：¥{self.view.total_amount:.2f}")
        address = self.addresses.default_address(self.app.user.id)
        if address:
            self.address_var.set(AddressService.format_address(address))
        else:
            self.address_var.set("尚未添加收货地址，请点击“管理地址”添加")
        self.checkout_button.config(
            state="normal" if self.view.lines and address else "disabled"
        )

    def _selected_line(self) -> CartLine | None:
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("提示", "请先选择一条购物车记录", parent=self)
            return None
        return self.lines.get(selection[0])

    def _increase(self) -> None:
        line = self._selected_line()
        if line is None:
            return
        try:
            self.cart.update_quantity(self.app.user.id, line.sku_id, line.quantity + 1)
        except CartError as exc:
            messagebox.showerror("修改失败", str(exc), parent=self)
            return
        self._load()

    def _decrease(self) -> None:
        line = self._selected_line()
        if line is None:
            return
        try:
            self.cart.update_quantity(self.app.user.id, line.sku_id, line.quantity - 1)
        except CartError as exc:
            messagebox.showerror("修改失败", str(exc), parent=self)
            return
        self._load()

    def _remove(self) -> None:
        line = self._selected_line()
        if line is None:
            return
        self.cart.remove_item(self.app.user.id, line.sku_id)
        self._load()

    def _clear(self) -> None:
        if not self.view.lines:
            return
        if not messagebox.askyesno("清空购物车", "确定清空全部商品吗？", parent=self):
            return
        self.cart.clear(self.app.user.id)
        self._load()

    def _open_address(self) -> None:
        AddressDialog(self, self.addresses, self.app.user.id, self._load)

    def _checkout(self) -> None:
        address = self.addresses.default_address(self.app.user.id)
        if address is None:
            messagebox.showinfo("提示", "请先添加收货地址", parent=self)
            return
        if not self.view.lines:
            messagebox.showinfo("提示", "购物车为空", parent=self)
            return
        try:
            order = self.app.orders.create_order(self.app.user.id, address.id)
        except OrderError as exc:
            messagebox.showerror("下单失败", str(exc), parent=self)
            return
        messagebox.showinfo(
            "下单成功",
            f"订单 {order.order_no} 已创建，金额 ¥{order.total_amount:.2f}。\n"
            "请在“我的订单”中完成模拟支付。",
            parent=self,
        )
        self.app.show_customer_orders()


class AddressDialog(tk.Toplevel):
    """List existing addresses and add a new one."""

    def __init__(
        self,
        parent: tk.Misc,
        service: AddressService,
        customer_id: int,
        on_saved,
    ) -> None:
        super().__init__(parent)
        self.service = service
        self.customer_id = customer_id
        self.on_saved = on_saved
        self.title("收货地址管理")
        self.geometry("560x650")
        self.resizable(False, False)
        self.configure(bg=BG)
        self.transient(parent)
        self.grab_set()
        self._build()
        self._load()

    def _build(self) -> None:
        label(self, "收货地址", 17, True).pack(fill="x", padx=18, pady=(16, 2))
        label(self, "南京大学仙林校区配送范围内可直接使用。", 9, fg=MUTED).pack(
            fill="x", padx=18, pady=(0, 8)
        )

        list_card = card(self)
        list_card.pack(fill="x", padx=18)
        self.tree = ttk.Treeview(
            list_card,
            columns=("receiver", "phone", "address"),
            show="headings",
            height=4,
        )
        for column, title, width in (
            ("receiver", "收货人", 80),
            ("phone", "电话", 110),
            ("address", "地址", 310),
        ):
            self.tree.heading(column, text=title)
            self.tree.column(column, width=width, anchor="w")
        self.tree.pack(fill="x", padx=8, pady=8)

        form = card(self)
        form.pack(fill="both", expand=True, padx=18, pady=(10, 0))
        self.vars: dict[str, tk.StringVar] = {
            key: tk.StringVar()
            for key in ("receiver", "phone", "province", "city", "district", "detail", "tag")
        }
        self.vars["province"].set("江苏省")
        self.vars["city"].set("南京市")
        self.vars["district"].set("栖霞区")
        self.vars["detail"].set("仙林大道 163 号南京大学仙林校区")
        self.vars["tag"].set("学校")

        fields = (
            ("收货人", "receiver"),
            ("手机号", "phone"),
            ("省", "province"),
            ("市", "city"),
            ("区", "district"),
            ("详细地址", "detail"),
            ("标签", "tag"),
        )
        for index, (title, key) in enumerate(fields):
            row = index // 2
            column = index % 2
            block = tk.Frame(form, bg=CARD)
            block.grid(row=row, column=column, sticky="ew", padx=10, pady=6)
            label(block, title, 9, True, bg=CARD).pack(anchor="w")
            tk.Entry(
                block,
                textvariable=self.vars[key],
                font=("Microsoft YaHei", 10),
                bg="#F3F4F6",
                relief="flat",
            ).pack(fill="x", ipady=5)
        form.grid_columnconfigure(0, weight=1)
        form.grid_columnconfigure(1, weight=1)

        button(self, "保存地址", self._save).pack(fill="x", padx=18, pady=12, ipady=4)

    def _load(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        for address in self.service.list_addresses(self.customer_id):
            self.tree.insert(
                "",
                "end",
                values=(
                    address.receiver,
                    address.phone,
                    f"{address.district}{address.detail}",
                ),
            )

    def _save(self) -> None:
        values = {key: variable.get() for key, variable in self.vars.items()}
        try:
            self.service.add_address(
                customer_id=self.customer_id,
                receiver=values["receiver"],
                phone=values["phone"],
                province=values["province"],
                city=values["city"],
                district=values["district"],
                detail=values["detail"],
                tag=values["tag"],
            )
        except AddressError as exc:
            messagebox.showerror("保存失败", str(exc), parent=self)
            return
        self._load()
        self.vars["receiver"].set("")
        self.vars["phone"].set("")
        self.on_saved()
        messagebox.showinfo("保存成功", "收货地址已添加。", parent=self)


