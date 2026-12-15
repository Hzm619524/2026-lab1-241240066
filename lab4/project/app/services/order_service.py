"""Order, payment, fulfillment, after-sales and admin use cases."""

from __future__ import annotations

import secrets
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime

from app.db import Database


class OrderError(Exception):
    """A user-facing order or fulfillment error."""


ORDER_TRANSITIONS: dict[str, set[str]] = {
    "待支付": {"待接单", "已取消"},
    "待接单": {"备餐中", "已退款"},
    "备餐中": {"待取餐", "已退款"},
    "待取餐": {"配送中", "配送异常", "已退款"},
    "配送中": {"已完成", "配送异常"},
    "配送异常": {"配送中", "已完成", "已取消", "已退款"},
    "已完成": set(),
    "已取消": set(),
    "已退款": set(),
}


@dataclass(slots=True)
class OrderItemView:
    """One immutable order line."""

    dish_name: str
    spec_name: str
    unit_price: float
    quantity: int
    subtotal: float


@dataclass(slots=True)
class OrderView:
    """An order row with display context."""

    id: int
    order_no: str
    customer_id: int
    customer_name: str
    store_id: int
    store_name: str
    address_snapshot: str
    status: str
    items_amount: float
    packaging_fee: float
    delivery_fee: float
    total_amount: float
    created_at: str
    paid_at: str | None = None
    completed_at: str | None = None
    version: int = 0
    delivery_status: str = ""
    courier_id: int | None = None
    courier_name: str = ""
    items: list[OrderItemView] = field(default_factory=list)


@dataclass(slots=True)
class AfterSalesView:
    """An after-sales case with display context."""

    id: int
    after_sales_no: str
    order_id: int
    order_no: str
    customer_name: str
    store_name: str
    reason: str
    status: str
    created_at: str
    amount: float


class OrderService:
    """The complete order lifecycle used by all four roles."""

    def __init__(self, db: Database) -> None:
        self.db = db

    @staticmethod
    def _now() -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    @staticmethod
    def _number(prefix: str) -> str:
        return f"{prefix}{datetime.now():%Y%m%d%H%M%S}{secrets.token_hex(2).upper()}"

    @staticmethod
    def _config(conn: sqlite3.Connection, key: str, default: float) -> float:
        row = conn.execute(
            "SELECT value FROM system_config WHERE key = ?", (key,)
        ).fetchone()
        try:
            return float(row["value"]) if row else default
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _log(
        conn: sqlite3.Connection,
        operator_id: int,
        role: str,
        action: str,
        object_type: str,
        object_id: int,
        before_status: str,
        after_status: str,
        remark: str = "",
    ) -> None:
        conn.execute(
            """
            INSERT INTO operation_logs(operator_id, role, action, object_type,
                                       object_id, before_status, after_status, remark)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                operator_id,
                role,
                action,
                object_type,
                object_id,
                before_status,
                after_status,
                remark,
            ),
        )

    @staticmethod
    def _transition(
        conn: sqlite3.Connection,
        order_id: int,
        target: str,
        operator_id: int,
        role: str,
        action: str,
        remark: str = "",
    ) -> str:
        row = conn.execute("SELECT status FROM orders WHERE id = ?", (order_id,)).fetchone()
        if row is None:
            raise OrderError("订单不存在")
        current = row["status"]
        if target not in ORDER_TRANSITIONS.get(current, set()):
            raise OrderError(f"订单当前为“{current}”，不能变更为“{target}”")
        conn.execute(
            "UPDATE orders SET status = ?, version = version + 1 WHERE id = ?",
            (target, order_id),
        )
        OrderService._log(
            conn, operator_id, role, action, "order", order_id, current, target, remark
        )
        return current

    @staticmethod
    def _base_sql() -> str:
        return """
            SELECT o.*, s.name AS store_name, u.username AS customer_name,
                   d.status AS delivery_status, d.courier_id,
                   c.username AS courier_name
            FROM orders o
            JOIN stores s ON s.id = o.store_id
            JOIN users u ON u.id = o.customer_id
            LEFT JOIN deliveries d ON d.order_id = o.id
            LEFT JOIN users c ON c.id = d.courier_id
        """

    @staticmethod
    def _view(row: sqlite3.Row, items: list[OrderItemView] | None = None) -> OrderView:
        return OrderView(
            id=int(row["id"]),
            order_no=row["order_no"],
            customer_id=int(row["customer_id"]),
            customer_name=row["customer_name"],
            store_id=int(row["store_id"]),
            store_name=row["store_name"],
            address_snapshot=row["address_snapshot"],
            status=row["status"],
            items_amount=float(row["items_amount"]),
            packaging_fee=float(row["packaging_fee"]),
            delivery_fee=float(row["delivery_fee"]),
            total_amount=float(row["total_amount"]),
            created_at=row["created_at"],
            paid_at=row["paid_at"],
            completed_at=row["completed_at"],
            version=int(row["version"]),
            delivery_status=row["delivery_status"] or "",
            courier_id=row["courier_id"],
            courier_name=row["courier_name"] or "",
            items=items or [],
        )

    def _fetch(self, conn: sqlite3.Connection, order_id: int) -> OrderView | None:
        row = conn.execute(self._base_sql() + " WHERE o.id = ?", (order_id,)).fetchone()
        return self._view(row) if row else None

    @staticmethod
    def _items(conn: sqlite3.Connection, order_id: int) -> list[OrderItemView]:
        rows = conn.execute(
            "SELECT * FROM order_items WHERE order_id = ? ORDER BY id", (order_id,)
        ).fetchall()
        return [
            OrderItemView(
                dish_name=row["dish_name"],
                spec_name=row["spec_name"],
                unit_price=float(row["unit_price"]),
                quantity=int(row["quantity"]),
                subtotal=float(row["subtotal"]),
            )
            for row in rows
        ]

    def get_order(self, order_id: int) -> OrderView | None:
        """Return one order with item snapshots."""
        conn = self.db.connect()
        try:
            row = conn.execute(
                self._base_sql() + " WHERE o.id = ?", (order_id,)
            ).fetchone()
            return self._view(row, self._items(conn, order_id)) if row else None
        finally:
            conn.close()

    def list_customer_orders(self, customer_id: int) -> list[OrderView]:
        """Return a customer's orders, newest first."""
        rows = self.db.query_all(
            self._base_sql() + " WHERE o.customer_id = ? ORDER BY o.id DESC",
            (customer_id,),
        )
        return [self._view(row) for row in rows]

    def create_order(self, customer_id: int, address_id: int) -> OrderView:
        """Create an unpaid order from the cart and reserve stock."""
        conn = self.db.connect()
        try:
            conn.execute("BEGIN")
            address = conn.execute(
                "SELECT * FROM addresses WHERE id = ? AND customer_id = ?",
                (address_id, customer_id),
            ).fetchone()
            if address is None:
                raise OrderError("请选择有效的收货地址")
            cart = conn.execute(
                "SELECT id FROM carts WHERE customer_id = ?", (customer_id,)
            ).fetchone()
            if cart is None:
                raise OrderError("购物车为空")
            rows = conn.execute(
                """
                SELECT ci.sku_id, ci.quantity, s.price, s.stock, s.unlimited,
                       s.spec_name, s.status AS sku_status,
                       d.name AS dish_name, d.status AS dish_status,
                       st.id AS store_id, st.name AS store_name,
                       st.audit_status, st.business_status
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
                raise OrderError("购物车为空")
            store_id = int(rows[0]["store_id"])
            if any(int(row["store_id"]) != store_id for row in rows):
                raise OrderError("购物车只能选择一家店铺")
            if rows[0]["audit_status"] != "已通过" or rows[0]["business_status"] != "营业中":
                raise OrderError("店铺当前不可下单")
            for row in rows:
                if row["dish_status"] != "在售" or row["sku_status"] != "在售":
                    raise OrderError(f"{row['dish_name']} 已下架或售罄")
                if not bool(row["unlimited"]) and int(row["stock"]) < int(row["quantity"]):
                    raise OrderError(f"{row['dish_name']} 库存不足")
            items_amount = sum(float(row["price"]) * int(row["quantity"]) for row in rows)
            packaging_fee = self._config(conn, "packaging_fee", 1.0)
            delivery_fee = self._config(conn, "delivery_fee", 3.0)
            total_amount = items_amount + packaging_fee + delivery_fee
            address_snapshot = (
                f"{address['receiver']}  {address['phone']}\n"
                f"{address['province']}{address['city']}{address['district']}{address['detail']}"
            )
            order_no = self._number("ORD")
            cursor = conn.execute(
                """
                INSERT INTO orders(order_no, customer_id, store_id, address_snapshot,
                                   status, items_amount, packaging_fee, delivery_fee,
                                   total_amount, version)
                VALUES (?, ?, ?, ?, '待支付', ?, ?, ?, ?, 0)
                """,
                (
                    order_no,
                    customer_id,
                    store_id,
                    address_snapshot,
                    items_amount,
                    packaging_fee,
                    delivery_fee,
                    total_amount,
                ),
            )
            order_id = int(cursor.lastrowid)
            for row in rows:
                quantity = int(row["quantity"])
                unit_price = float(row["price"])
                subtotal = unit_price * quantity
                if not bool(row["unlimited"]):
                    updated = conn.execute(
                        "UPDATE skus SET stock = stock - ? WHERE id = ? AND stock >= ?",
                        (quantity, row["sku_id"], quantity),
                    )
                    if updated.rowcount == 0:
                        raise OrderError(f"{row['dish_name']} 库存不足")
                conn.execute(
                    """
                    INSERT INTO order_items(order_id, sku_id, dish_name, spec_name,
                                            unit_price, quantity, packaging_fee, subtotal)
                    VALUES (?, ?, ?, ?, ?, ?, 0, ?)
                    """,
                    (
                        order_id,
                        row["sku_id"],
                        row["dish_name"],
                        row["spec_name"],
                        unit_price,
                        quantity,
                        subtotal,
                    ),
                )
            conn.execute(
                "INSERT INTO payments(payment_no, order_id, amount, status) "
                "VALUES (?, ?, ?, '待支付')",
                (self._number("PAY"), order_id, total_amount),
            )
            conn.execute("DELETE FROM cart_items WHERE cart_id = ?", (cart["id"],))
            self._log(
                conn,
                customer_id,
                "customer",
                "create_order",
                "order",
                order_id,
                "",
                "待支付",
                f"金额 {total_amount:.2f}",
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        order = self.get_order(order_id)
        if order is None:
            raise RuntimeError("创建订单后无法读取订单")
        return order

    def pay_order(self, customer_id: int, order_id: int) -> None:
        """Simulate a successful payment and move the order to 待接单."""
        conn = self.db.connect()
        try:
            conn.execute("BEGIN")
            order = conn.execute(
                "SELECT * FROM orders WHERE id = ? AND customer_id = ?",
                (order_id, customer_id),
            ).fetchone()
            if order is None:
                raise OrderError("订单不存在")
            if order["status"] != "待支付":
                raise OrderError("订单不是待支付状态")
            payment = conn.execute(
                "SELECT * FROM payments WHERE order_id = ? ORDER BY id DESC LIMIT 1",
                (order_id,),
            ).fetchone()
            if payment is None:
                raise OrderError("支付记录不存在")
            now = self._now()
            conn.execute(
                "UPDATE payments SET status = '支付成功', paid_at = ? WHERE id = ?",
                (now, payment["id"]),
            )
            conn.execute("UPDATE orders SET paid_at = ? WHERE id = ?", (now, order_id))
            self._transition(
                conn, order_id, "待接单", customer_id, "customer", "pay_order"
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    @staticmethod
    def _restore_stock(conn: sqlite3.Connection, order_id: int) -> None:
        rows = conn.execute(
            """
            SELECT oi.sku_id, oi.quantity, s.unlimited
            FROM order_items oi JOIN skus s ON s.id = oi.sku_id
            WHERE oi.order_id = ?
            """,
            (order_id,),
        ).fetchall()
        for row in rows:
            if not bool(row["unlimited"]):
                conn.execute(
                    "UPDATE skus SET stock = stock + ? WHERE id = ?",
                    (row["quantity"], row["sku_id"]),
                )

    @staticmethod
    def _create_refund(
        conn: sqlite3.Connection,
        order_id: int,
        amount: float,
        reason: str,
    ) -> int:
        cursor = conn.execute(
            "INSERT INTO refunds(refund_no, order_id, amount, reason, status, created_at) "
            "VALUES (?, ?, ?, ?, '已退款', ?)",
            (OrderService._number("REF"), order_id, amount, reason, OrderService._now()),
        )
        return int(cursor.lastrowid)

    def cancel_order(self, customer_id: int, order_id: int, reason: str = "顾客取消") -> None:
        """Cancel an unpaid order or refund a paid order that is not yet prepared."""
        conn = self.db.connect()
        try:
            conn.execute("BEGIN")
            order = conn.execute(
                "SELECT * FROM orders WHERE id = ? AND customer_id = ?",
                (order_id, customer_id),
            ).fetchone()
            if order is None:
                raise OrderError("订单不存在")
            current = order["status"]
            if current == "待支付":
                conn.execute(
                    "UPDATE payments SET status = '已取消' WHERE order_id = ?",
                    (order_id,),
                )
                self._transition(
                    conn, order_id, "已取消", customer_id, "customer", "cancel_order", reason
                )
                self._restore_stock(conn, order_id)
            elif current == "待接单":
                self._create_refund(conn, order_id, float(order["total_amount"]), reason)
                self._transition(
                    conn, order_id, "已退款", customer_id, "customer", "cancel_order", reason
                )
                self._restore_stock(conn, order_id)
            else:
                raise OrderError(f"订单当前为“{current}”，不能由顾客取消")
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _merchant_store_ids(self, conn: sqlite3.Connection, merchant_id: int) -> list[int]:
        rows = conn.execute(
            "SELECT store_id FROM store_staff WHERE user_id = ?", (merchant_id,)
        ).fetchall()
        return [int(row["store_id"]) for row in rows]

    def _assert_merchant(self, conn: sqlite3.Connection, merchant_id: int, order_id: int) -> None:
        row = conn.execute(
            """
            SELECT 1 FROM orders o
            JOIN store_staff ss ON ss.store_id = o.store_id
            WHERE o.id = ? AND ss.user_id = ?
            """,
            (order_id, merchant_id),
        ).fetchone()
        if row is None:
            raise OrderError("无权操作该店铺的订单")

    def merchant_orders(self, merchant_id: int, statuses: list[str] | None = None) -> list[OrderView]:
        """Return orders belonging to a merchant's stores."""
        conn = self.db.connect()
        try:
            store_ids = self._merchant_store_ids(conn, merchant_id)
            if not store_ids:
                return []
            placeholders = ",".join("?" for _ in store_ids)
            sql = self._base_sql() + f" WHERE o.store_id IN ({placeholders})"
            params: list[object] = list(store_ids)
            if statuses:
                sql += " AND o.status IN (" + ",".join("?" for _ in statuses) + ")"
                params.extend(statuses)
            sql += " ORDER BY o.id DESC"
            rows = conn.execute(sql, params).fetchall()
            return [self._view(row) for row in rows]
        finally:
            conn.close()

    def accept_order(self, merchant_id: int, order_id: int) -> None:
        """Accept a pending order."""
        conn = self.db.connect()
        try:
            conn.execute("BEGIN")
            self._assert_merchant(conn, merchant_id, order_id)
            self._transition(conn, order_id, "备餐中", merchant_id, "merchant", "accept_order")
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def reject_order(self, merchant_id: int, order_id: int, reason: str = "商家拒单") -> None:
        """Reject a pending order and refund it."""
        conn = self.db.connect()
        try:
            conn.execute("BEGIN")
            self._assert_merchant(conn, merchant_id, order_id)
            order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
            if order is None:
                raise OrderError("订单不存在")
            if order["status"] != "待接单":
                raise OrderError("只有待接单订单可以拒单")
            self._create_refund(conn, order_id, float(order["total_amount"]), reason)
            self._transition(
                conn, order_id, "已退款", merchant_id, "merchant", "reject_order", reason
            )
            self._restore_stock(conn, order_id)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def prepare_order(self, merchant_id: int, order_id: int) -> None:
        """Mark an order as prepared and put it into the delivery pool."""
        conn = self.db.connect()
        try:
            conn.execute("BEGIN")
            self._assert_merchant(conn, merchant_id, order_id)
            self._transition(conn, order_id, "待取餐", merchant_id, "merchant", "prepare_order")
            delivery = conn.execute(
                "SELECT id FROM deliveries WHERE order_id = ?", (order_id,)
            ).fetchone()
            if delivery is None:
                conn.execute(
                    "INSERT INTO deliveries(delivery_no, order_id, status) "
                    "VALUES (?, ?, '待抢单')",
                    (self._number("DLV"), order_id),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def merchant_stock(self, merchant_id: int) -> list[sqlite3.Row]:
        """Return SKUs belonging to a merchant's stores."""
        conn = self.db.connect()
        try:
            store_ids = self._merchant_store_ids(conn, merchant_id)
            if not store_ids:
                return []
            placeholders = ",".join("?" for _ in store_ids)
            return conn.execute(
                f"""
                SELECT s.id AS sku_id, s.spec_name, s.price, s.stock, s.daily_stock,
                       s.unlimited, s.status, d.name AS dish_name,
                       st.name AS store_name
                FROM skus s
                JOIN dishes d ON d.id = s.dish_id
                JOIN stores st ON st.id = d.store_id
                WHERE d.store_id IN ({placeholders})
                ORDER BY st.id, d.id, s.price
                """,
                store_ids,
            ).fetchall()
        finally:
            conn.close()

    def update_stock(self, merchant_id: int, sku_id: int, stock: int) -> None:
        """Update one SKU's stock and sold-out state."""
        if stock < 0:
            raise OrderError("库存不能为负数")
        conn = self.db.connect()
        try:
            conn.execute("BEGIN")
            row = conn.execute(
                """
                SELECT s.stock, s.unlimited, d.store_id
                FROM skus s JOIN dishes d ON d.id = s.dish_id
                WHERE s.id = ?
                """,
                (sku_id,),
            ).fetchone()
            if row is None:
                raise OrderError("SKU 不存在")
            owner = conn.execute(
                "SELECT 1 FROM store_staff WHERE store_id = ? AND user_id = ?",
                (row["store_id"], merchant_id),
            ).fetchone()
            if owner is None:
                raise OrderError("无权修改该菜品库存")
            status = "售罄" if stock == 0 and not bool(row["unlimited"]) else "在售"
            conn.execute(
                "UPDATE skus SET stock = ?, status = ? WHERE id = ?",
                (stock, status, sku_id),
            )
            self._log(
                conn,
                merchant_id,
                "merchant",
                "update_stock",
                "sku",
                sku_id,
                str(row["stock"]),
                str(stock),
                "",
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def delivery_pool(self) -> list[OrderView]:
        """Return prepared orders still waiting for a courier."""
        rows = self.db.query_all(
            self._base_sql()
            + " WHERE o.status = '待取餐' AND (d.courier_id IS NULL OR d.id IS NULL)"
            + " ORDER BY o.id"
        )
        return [self._view(row) for row in rows]

    def courier_orders(self, courier_id: int) -> list[OrderView]:
        """Return deliveries assigned to a courier."""
        rows = self.db.query_all(
            self._base_sql()
            + " WHERE d.courier_id = ? AND o.status IN ('待取餐','配送中','配送异常')"
            + " ORDER BY o.id DESC",
            (courier_id,),
        )
        return [self._view(row) for row in rows]

    def grab_delivery(self, courier_id: int, order_id: int) -> None:
        """Claim a prepared order from the delivery pool."""
        conn = self.db.connect()
        try:
            conn.execute("BEGIN")
            order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
            if order is None:
                raise OrderError("订单不存在")
            if order["status"] != "待取餐":
                raise OrderError("订单不在待取餐状态")
            delivery = conn.execute(
                "SELECT * FROM deliveries WHERE order_id = ?", (order_id,)
            ).fetchone()
            if delivery is None:
                conn.execute(
                    "INSERT INTO deliveries(delivery_no, order_id, courier_id, status) "
                    "VALUES (?, ?, ?, '待取餐')",
                    (self._number("DLV"), order_id, courier_id),
                )
            elif delivery["courier_id"] is not None:
                raise OrderError("该配送单已被其他配送员抢走")
            else:
                conn.execute(
                    "UPDATE deliveries SET courier_id = ?, status = '待取餐' WHERE id = ?",
                    (courier_id, delivery["id"]),
                )
            self._log(
                conn,
                courier_id,
                "courier",
                "grab_delivery",
                "order",
                order_id,
                order["status"],
                order["status"],
                "",
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _assert_courier(self, conn: sqlite3.Connection, courier_id: int, order_id: int) -> None:
        row = conn.execute(
            "SELECT 1 FROM deliveries WHERE order_id = ? AND courier_id = ?",
            (order_id, courier_id),
        ).fetchone()
        if row is None:
            raise OrderError("这不是你的配送任务")

    def pickup_order(self, courier_id: int, order_id: int) -> None:
        """Confirm pickup and move the order to 配送中."""
        conn = self.db.connect()
        try:
            conn.execute("BEGIN")
            self._assert_courier(conn, courier_id, order_id)
            self._transition(conn, order_id, "配送中", courier_id, "courier", "pickup_order")
            conn.execute(
                "UPDATE deliveries SET status = '配送中', picked_at = ? WHERE order_id = ?",
                (self._now(), order_id),
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def deliver_order(self, courier_id: int, order_id: int) -> None:
        """Confirm delivery and complete the order."""
        conn = self.db.connect()
        try:
            conn.execute("BEGIN")
            self._assert_courier(conn, courier_id, order_id)
            self._transition(conn, order_id, "已完成", courier_id, "courier", "deliver_order")
            now = self._now()
            conn.execute(
                "UPDATE deliveries SET status = '已送达', delivered_at = ? WHERE order_id = ?",
                (now, order_id),
            )
            conn.execute("UPDATE orders SET completed_at = ? WHERE id = ?", (now, order_id))
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def report_exception(self, courier_id: int, order_id: int, reason: str) -> None:
        """Report a delivery exception."""
        if not reason.strip():
            raise OrderError("请填写异常原因")
        conn = self.db.connect()
        try:
            conn.execute("BEGIN")
            self._assert_courier(conn, courier_id, order_id)
            self._transition(
                conn, order_id, "配送异常", courier_id, "courier", "report_exception", reason
            )
            conn.execute(
                "UPDATE deliveries SET status = '配送异常' WHERE order_id = ?", (order_id,)
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def resolve_exception(
        self,
        admin_id: int,
        order_id: int,
        customer_responsible: bool,
    ) -> None:
        """Resolve a delivery exception by responsibility."""
        conn = self.db.connect()
        try:
            conn.execute("BEGIN")
            order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
            if order is None:
                raise OrderError("订单不存在")
            if order["status"] != "配送异常":
                raise OrderError("订单不在配送异常状态")
            if customer_responsible:
                self._transition(
                    conn, order_id, "已取消", admin_id, "admin", "resolve_exception", "顾客责任"
                )
            else:
                self._create_refund(
                    conn, order_id, float(order["total_amount"]), "配送异常，平台退款"
                )
                self._transition(
                    conn, order_id, "已退款", admin_id, "admin", "resolve_exception", "配送方责任"
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def request_after_sales(self, customer_id: int, order_id: int, reason: str) -> None:
        """Create an independent after-sales case for a completed order."""
        if not reason.strip():
            raise OrderError("请填写售后原因")
        conn = self.db.connect()
        try:
            conn.execute("BEGIN")
            order = conn.execute(
                "SELECT * FROM orders WHERE id = ? AND customer_id = ?",
                (order_id, customer_id),
            ).fetchone()
            if order is None:
                raise OrderError("订单不存在")
            if order["status"] != "已完成":
                raise OrderError("只有已完成订单可以申请售后")
            active = conn.execute(
                "SELECT 1 FROM after_sales WHERE order_id = ? AND status = '处理中'",
                (order_id,),
            ).fetchone()
            if active:
                raise OrderError("该订单已有处理中的售后单")
            conn.execute(
                "INSERT INTO after_sales(after_sales_no, order_id, customer_id, reason, status) "
                "VALUES (?, ?, ?, ?, '处理中')",
                (self._number("AS"), order_id, customer_id, reason),
            )
            self._log(
                conn,
                customer_id,
                "customer",
                "request_after_sales",
                "order",
                order_id,
                order["status"],
                order["status"],
                reason,
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def after_sales_list(self, status: str | None = None) -> list[AfterSalesView]:
        """Return after-sales cases with display context."""
        sql = """
            SELECT a.*, o.order_no, o.total_amount,
                   u.username AS customer_name, s.name AS store_name
            FROM after_sales a
            JOIN orders o ON o.id = a.order_id
            JOIN users u ON u.id = a.customer_id
            JOIN stores s ON s.id = o.store_id
        """
        params: tuple[object, ...] = ()
        if status:
            sql += " WHERE a.status = ?"
            params = (status,)
        sql += " ORDER BY a.id DESC"
        rows = self.db.query_all(sql, params)
        return [
            AfterSalesView(
                id=int(row["id"]),
                after_sales_no=row["after_sales_no"],
                order_id=int(row["order_id"]),
                order_no=row["order_no"],
                customer_name=row["customer_name"],
                store_name=row["store_name"],
                reason=row["reason"],
                status=row["status"],
                created_at=row["created_at"],
                amount=float(row["total_amount"]),
            )
            for row in rows
        ]

    def review_after_sales(
        self,
        admin_id: int,
        after_sales_id: int,
        approve: bool,
        remark: str = "",
    ) -> None:
        """Approve or reject an after-sales case."""
        conn = self.db.connect()
        try:
            conn.execute("BEGIN")
            case = conn.execute(
                "SELECT * FROM after_sales WHERE id = ?", (after_sales_id,)
            ).fetchone()
            if case is None:
                raise OrderError("售后单不存在")
            if case["status"] != "处理中":
                raise OrderError("售后单已处理")
            order = conn.execute(
                "SELECT * FROM orders WHERE id = ?", (case["order_id"],)
            ).fetchone()
            if order is None:
                raise OrderError("原订单不存在")
            if approve:
                self._create_refund(
                    conn,
                    order["id"],
                    float(order["total_amount"]),
                    f"售后退款：{case['reason']}",
                )
                conn.execute(
                    "UPDATE after_sales SET status = '已同意' WHERE id = ?", (after_sales_id,)
                )
            else:
                conn.execute(
                    "UPDATE after_sales SET status = '已驳回' WHERE id = ?", (after_sales_id,)
                )
            self._log(
                conn,
                admin_id,
                "admin",
                "review_after_sales",
                "after_sales",
                after_sales_id,
                "处理中",
                "已同意" if approve else "已驳回",
                remark,
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def audit_store(self, admin_id: int, store_id: int, approve: bool) -> None:
        """Approve or reject a store application."""
        conn = self.db.connect()
        try:
            conn.execute("BEGIN")
            store = conn.execute("SELECT * FROM stores WHERE id = ?", (store_id,)).fetchone()
            if store is None:
                raise OrderError("店铺不存在")
            status = "已通过" if approve else "已驳回"
            conn.execute("UPDATE stores SET audit_status = ? WHERE id = ?", (status, store_id))
            self._log(
                conn,
                admin_id,
                "admin",
                "audit_store",
                "store",
                store_id,
                store["audit_status"],
                status,
                "",
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def set_user_status(self, admin_id: int, user_id: int, enable: bool) -> None:
        """Enable or disable a user account."""
        if admin_id == user_id:
            raise OrderError("不能封禁自己")
        conn = self.db.connect()
        try:
            conn.execute("BEGIN")
            user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            if user is None:
                raise OrderError("用户不存在")
            status = "ACTIVE" if enable else "DISABLED"
            conn.execute("UPDATE users SET status = ? WHERE id = ?", (status, user_id))
            self._log(
                conn,
                admin_id,
                "admin",
                "set_user_status",
                "user",
                user_id,
                user["status"],
                status,
                "",
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def stats(self) -> dict[str, float | int]:
        """Return platform-level counts for the admin dashboard."""
        conn = self.db.connect()
        try:
            def scalar(sql: str, params: tuple[object, ...] = ()) -> float:
                row = conn.execute(sql, params).fetchone()
                return float(row[0]) if row and row[0] is not None else 0.0

            return {
                "users": int(scalar("SELECT COUNT(*) FROM users")),
                "stores": int(scalar("SELECT COUNT(*) FROM stores")),
                "orders": int(scalar("SELECT COUNT(*) FROM orders")),
                "revenue": scalar("SELECT SUM(amount) FROM payments WHERE status = '支付成功'"),
                "refunds": scalar("SELECT SUM(amount) FROM refunds WHERE status = '已退款'"),
                "pending_stores": int(
                    scalar("SELECT COUNT(*) FROM stores WHERE audit_status = '待审核'")
                ),
                "after_sales": int(
                    scalar("SELECT COUNT(*) FROM after_sales WHERE status = '处理中'")
                ),
                "delivery_exceptions": int(
                    scalar("SELECT COUNT(*) FROM orders WHERE status = '配送异常'")
                ),
            }
        finally:
            conn.close()

    def operation_logs(self, limit: int = 100) -> list[sqlite3.Row]:
        """Return the newest operation logs."""
        return self.db.query_all(
            "SELECT * FROM operation_logs ORDER BY id DESC LIMIT ?", (limit,)
        )

    def pending_stores(self) -> list[sqlite3.Row]:
        """Return stores waiting for audit."""
        return self.db.query_all(
            "SELECT * FROM stores WHERE audit_status = '待审核' ORDER BY id"
        )

    def list_users(self) -> list[sqlite3.Row]:
        """Return users for the admin user-management page."""
        return self.db.query_all("SELECT * FROM users ORDER BY id")

    def delivery_exceptions(self) -> list[OrderView]:
        """Return orders in the delivery-exception state."""
        rows = self.db.query_all(
            self._base_sql() + " WHERE o.status = '配送异常' ORDER BY o.id DESC"
        )
        return [self._view(row) for row in rows]
