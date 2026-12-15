"""Shopping cart use cases."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field

from app.db import Database


class CartError(Exception):
    """A user-facing cart error."""


@dataclass(frozen=True, slots=True)
class CartLine:
    """A cart line enriched with dish, SKU and store information."""

    sku_id: int
    dish_name: str
    spec_name: str
    price: float
    quantity: int
    stock: int
    unlimited: bool
    subtotal: float
    store_id: int
    store_name: str


@dataclass(slots=True)
class CartView:
    """The complete cart state shown by the UI."""

    store_id: int | None = None
    store_name: str = ""
    lines: list[CartLine] = field(default_factory=list)
    items_amount: float = 0.0
    packaging_fee: float = 0.0
    delivery_fee: float = 0.0
    total_amount: float = 0.0

    @property
    def count(self) -> int:
        """Total quantity of all lines."""
        return sum(line.quantity for line in self.lines)


class CartService:
    """Add, update and remove cart items for one customer."""

    def __init__(self, db: Database) -> None:
        self.db = db

    @staticmethod
    def _ensure_cart(conn: sqlite3.Connection, customer_id: int) -> int:
        row = conn.execute(
            "SELECT id FROM carts WHERE customer_id = ?", (customer_id,)
        ).fetchone()
        if row:
            return int(row["id"])
        cursor = conn.execute(
            "INSERT INTO carts(customer_id) VALUES (?)", (customer_id,)
        )
        return int(cursor.lastrowid)

    @staticmethod
    def _config_float(conn: sqlite3.Connection, key: str, default: float) -> float:
        row = conn.execute(
            "SELECT value FROM system_config WHERE key = ?", (key,)
        ).fetchone()
        if row is None:
            return default
        try:
            return float(row["value"])
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _sku_context(conn: sqlite3.Connection, sku_id: int) -> sqlite3.Row | None:
        return conn.execute(
            """
            SELECT s.id AS sku_id, s.price, s.stock, s.unlimited,
                   s.status AS sku_status,
                   d.id AS dish_id, d.name AS dish_name, d.status AS dish_status,
                   st.id AS store_id, st.name AS store_name,
                   st.audit_status, st.business_status
            FROM skus s
            JOIN dishes d ON d.id = s.dish_id
            JOIN stores st ON st.id = d.store_id
            WHERE s.id = ?
            """,
            (sku_id,),
        ).fetchone()

    @staticmethod
    def _validate_purchasable(row: sqlite3.Row, quantity: int) -> None:
        if row["sku_status"] != "在售" or row["dish_status"] != "在售":
            raise CartError("该菜品已下架")
        if row["audit_status"] != "已通过":
            raise CartError("店铺尚未通过审核")
        if row["business_status"] != "营业中":
            raise CartError("店铺当前不在营业中，暂不能加购")
        if quantity <= 0:
            raise CartError("数量必须大于 0")
        if not bool(row["unlimited"]) and quantity > int(row["stock"]):
            raise CartError(f"库存不足，当前仅剩 {row['stock']} 份")

    def add_item(self, customer_id: int, sku_id: int, quantity: int = 1) -> None:
        """Add a SKU to the customer's cart, keeping a single store per cart."""
        conn = self.db.connect()
        try:
            conn.execute("BEGIN")
            cart_id = self._ensure_cart(conn, customer_id)
            sku = self._sku_context(conn, sku_id)
            if sku is None:
                raise CartError("商品不存在")
            self._validate_purchasable(sku, quantity)

            store_rows = conn.execute(
                """
                SELECT DISTINCT d.store_id
                FROM cart_items ci
                JOIN skus s ON s.id = ci.sku_id
                JOIN dishes d ON d.id = s.dish_id
                WHERE ci.cart_id = ?
                """,
                (cart_id,),
            ).fetchall()
            if any(int(row["store_id"]) != int(sku["store_id"]) for row in store_rows):
                raise CartError("购物车只能选择一家店铺，请先清空购物车")

            existing = conn.execute(
                "SELECT quantity FROM cart_items WHERE cart_id = ? AND sku_id = ?",
                (cart_id, sku_id),
            ).fetchone()
            new_quantity = (int(existing["quantity"]) if existing else 0) + quantity
            self._validate_purchasable(sku, new_quantity)
            if existing:
                conn.execute(
                    "UPDATE cart_items SET quantity = ?, price_snapshot = ? "
                    "WHERE cart_id = ? AND sku_id = ?",
                    (new_quantity, float(sku["price"]), cart_id, sku_id),
                )
            else:
                conn.execute(
                    "INSERT INTO cart_items(cart_id, sku_id, quantity, price_snapshot) "
                    "VALUES (?, ?, ?, ?)",
                    (cart_id, sku_id, quantity, float(sku["price"])),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def update_quantity(self, customer_id: int, sku_id: int, quantity: int) -> None:
        """Set a line quantity; zero removes the line."""
        conn = self.db.connect()
        try:
            conn.execute("BEGIN")
            cart = conn.execute(
                "SELECT id FROM carts WHERE customer_id = ?", (customer_id,)
            ).fetchone()
            if cart is None:
                raise CartError("购物车为空")
            cart_id = int(cart["id"])
            line = conn.execute(
                "SELECT id FROM cart_items WHERE cart_id = ? AND sku_id = ?",
                (cart_id, sku_id),
            ).fetchone()
            if line is None:
                raise CartError("购物车中没有该商品")
            if quantity <= 0:
                conn.execute(
                    "DELETE FROM cart_items WHERE cart_id = ? AND sku_id = ?",
                    (cart_id, sku_id),
                )
            else:
                sku = self._sku_context(conn, sku_id)
                if sku is None:
                    raise CartError("商品不存在")
                self._validate_purchasable(sku, quantity)
                conn.execute(
                    "UPDATE cart_items SET quantity = ?, price_snapshot = ? "
                    "WHERE cart_id = ? AND sku_id = ?",
                    (quantity, float(sku["price"]), cart_id, sku_id),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def remove_item(self, customer_id: int, sku_id: int) -> None:
        """Remove one SKU from the cart."""
        conn = self.db.connect()
        try:
            conn.execute(
                """
                DELETE FROM cart_items
                WHERE sku_id = ? AND cart_id = (
                    SELECT id FROM carts WHERE customer_id = ?
                )
                """,
                (sku_id, customer_id),
            )
            conn.commit()
        finally:
            conn.close()

    def clear(self, customer_id: int) -> None:
        """Remove every line from the cart."""
        conn = self.db.connect()
        try:
            conn.execute(
                """
                DELETE FROM cart_items
                WHERE cart_id = (SELECT id FROM carts WHERE customer_id = ?)
                """,
                (customer_id,),
            )
            conn.commit()
        finally:
            conn.close()

    def get_cart(self, customer_id: int) -> CartView:
        """Return the cart with current prices and order-level fees."""
        conn = self.db.connect()
        try:
            cart = conn.execute(
                "SELECT id FROM carts WHERE customer_id = ?", (customer_id,)
            ).fetchone()
            if cart is None:
                return CartView()
            rows = conn.execute(
                """
                SELECT ci.sku_id, ci.quantity, s.price, s.stock, s.unlimited,
                       d.name AS dish_name, s.spec_name, st.id AS store_id,
                       st.name AS store_name
                FROM cart_items ci
                JOIN skus s ON s.id = ci.sku_id
                JOIN dishes d ON d.id = s.dish_id
                JOIN stores st ON st.id = d.store_id
                WHERE ci.cart_id = ?
                ORDER BY ci.id
                """,
                (cart["id"],),
            ).fetchall()
            if not rows:
                return CartView()
            lines = [
                CartLine(
                    sku_id=int(row["sku_id"]),
                    dish_name=row["dish_name"],
                    spec_name=row["spec_name"],
                    price=float(row["price"]),
                    quantity=int(row["quantity"]),
                    stock=int(row["stock"]),
                    unlimited=bool(row["unlimited"]),
                    subtotal=float(row["price"]) * int(row["quantity"]),
                    store_id=int(row["store_id"]),
                    store_name=row["store_name"],
                )
                for row in rows
            ]
            items_amount = sum(line.subtotal for line in lines)
            packaging = self._config_float(conn, "packaging_fee", 1.0)
            delivery = self._config_float(conn, "delivery_fee", 3.0)
            return CartView(
                store_id=lines[0].store_id,
                store_name=lines[0].store_name,
                lines=lines,
                items_amount=items_amount,
                packaging_fee=packaging,
                delivery_fee=delivery,
                total_amount=items_amount + packaging + delivery,
            )
        finally:
            conn.close()
