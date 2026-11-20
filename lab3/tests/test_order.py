"""Tests for order creation, payment and cancellation."""

from __future__ import annotations

import unittest

from app.services.cart_service import CartService
from app.services.order_service import OrderError, OrderService
from tests.support import DbTestCase


class OrderServiceTest(DbTestCase):
    """Order totals, stock reservation, payment and cancellation."""

    def setUp(self) -> None:
        super().setUp()
        self.orders = OrderService(self.db)
        self.cart = CartService(self.db)
        self.customer_id = self.user_id("customer")
        self.address_id = self.address_id(self.customer_id)
        self.duck = self.sku_id("金陵盐水鸭", "中份")
        self.rice_ball = self.sku_id("赤豆元宵", "大杯")

    def _create(self):
        self.cart.add_item(self.customer_id, self.duck, 1)
        return self.orders.create_order(self.customer_id, self.address_id)

    def _stock(self, sku_id: int) -> int:
        row = self.db.query_one("SELECT stock FROM skus WHERE id = ?", (sku_id,))
        assert row is not None
        return int(row["stock"])

    def test_create_order_snapshot_and_stock(self) -> None:
        before = self._stock(self.duck)
        order = self._create()
        self.assertEqual(order.status, "待支付")
        self.assertEqual(order.store_name, "金陵风味")
        self.assertAlmostEqual(order.items_amount, 26.0)
        self.assertAlmostEqual(order.total_amount, 30.0)
        self.assertEqual(self._stock(self.duck), before - 1)
        self.assertEqual(len(order.items), 1)
        self.assertEqual(order.items[0].dish_name, "金陵盐水鸭")
        self.assertEqual(self.cart.get_cart(self.customer_id).count, 0)

    def test_empty_cart_is_rejected(self) -> None:
        with self.assertRaisesRegex(OrderError, "购物车为空"):
            self.orders.create_order(self.customer_id, self.address_id)

    def test_invalid_address_is_rejected(self) -> None:
        self.cart.add_item(self.customer_id, self.duck, 1)
        with self.assertRaisesRegex(OrderError, "有效的收货地址"):
            self.orders.create_order(self.customer_id, 99999)

    def test_pay_order(self) -> None:
        order = self._create()
        self.orders.pay_order(self.customer_id, order.id)
        paid = self.orders.get_order(order.id)
        assert paid is not None
        self.assertEqual(paid.status, "待接单")
        self.assertIsNotNone(paid.paid_at)
        payment = self.db.query_one(
            "SELECT status FROM payments WHERE order_id = ?", (order.id,)
        )
        self.assertEqual(payment["status"], "支付成功")

    def test_cancel_unpaid_restores_stock(self) -> None:
        before = self._stock(self.duck)
        order = self._create()
        self.orders.cancel_order(self.customer_id, order.id)
        cancelled = self.orders.get_order(order.id)
        assert cancelled is not None
        self.assertEqual(cancelled.status, "已取消")
        self.assertEqual(self._stock(self.duck), before)
        payment = self.db.query_one(
            "SELECT status FROM payments WHERE order_id = ?", (order.id,)
        )
        self.assertEqual(payment["status"], "已取消")

    def test_cancel_paid_order_refunds_and_restores_stock(self) -> None:
        before = self._stock(self.duck)
        order = self._create()
        self.orders.pay_order(self.customer_id, order.id)
        self.orders.cancel_order(self.customer_id, order.id)
        refunded = self.orders.get_order(order.id)
        assert refunded is not None
        self.assertEqual(refunded.status, "已退款")
        self.assertEqual(self._stock(self.duck), before)
        refund = self.db.query_one("SELECT * FROM refunds WHERE order_id = ?", (order.id,))
        self.assertIsNotNone(refund)
        self.assertEqual(refund["status"], "已退款")

    def test_cannot_pay_cancelled_order(self) -> None:
        order = self._create()
        self.orders.cancel_order(self.customer_id, order.id)
        with self.assertRaisesRegex(OrderError, "不是待支付状态"):
            self.orders.pay_order(self.customer_id, order.id)

    def test_customer_cannot_pay_another_customers_order(self) -> None:
        order = self._create()
        other = self.user_id("demo")
        with self.assertRaisesRegex(OrderError, "订单不存在"):
            self.orders.pay_order(other, order.id)

    def test_list_customer_orders(self) -> None:
        order = self._create()
        orders = self.orders.list_customer_orders(self.customer_id)
        self.assertEqual([item.id for item in orders], [order.id])


if __name__ == "__main__":
    unittest.main()
