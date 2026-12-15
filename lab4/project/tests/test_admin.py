"""Tests for admin audit, user status, statistics and logs."""

from __future__ import annotations

import unittest

from app.services.auth_service import AuthError, AuthService
from app.services.cart_service import CartService
from app.services.order_service import OrderError, OrderService
from tests.support import DbTestCase


class AdminServiceTest(DbTestCase):
    """Admin operations around stores, users and reporting."""

    def setUp(self) -> None:
        super().setUp()
        self.orders = OrderService(self.db)
        self.cart = CartService(self.db)
        self.auth = AuthService(self.db)
        self.admin_id = self.user_id("admin")
        self.customer_id = self.user_id("customer")
        self.merchant_id = self.user_id("merchant")
        self.address_id = self.address_id(self.customer_id)
        self.duck = self.sku_id("金陵盐水鸭", "中份")

    def _create_pending_store(self) -> int:
        conn = self.db.connect()
        try:
            cursor = conn.execute(
                """
                INSERT INTO stores(merchant_id, name, phone, address, category,
                                   audit_status, business_status, delivery_radius)
                VALUES (?, '待审核小馆', '025-88880009', '南京市栖霞区仙林大道 1 号',
                        '金陵小吃', '待审核', '休息中', 2000)
                """,
                (self.merchant_id,),
            )
            store_id = int(cursor.lastrowid)
            conn.commit()
            return store_id
        finally:
            conn.close()

    def test_audit_store(self) -> None:
        store_id = self._create_pending_store()
        self.assertEqual(len(self.orders.pending_stores()), 1)
        self.orders.audit_store(self.admin_id, store_id, True)
        store = self.db.query_one("SELECT audit_status FROM stores WHERE id = ?", (store_id,))
        self.assertEqual(store["audit_status"], "已通过")
        self.assertEqual(self.orders.pending_stores(), [])

    def test_user_can_be_disabled_and_enabled(self) -> None:
        self.orders.set_user_status(self.admin_id, self.customer_id, False)
        with self.assertRaisesRegex(AuthError, "账号已被封禁"):
            self.auth.login("customer", "123456", "customer")
        self.orders.set_user_status(self.admin_id, self.customer_id, True)
        self.assertEqual(self.auth.login("customer", "123456", "customer").id, self.customer_id)

    def test_admin_cannot_disable_self(self) -> None:
        with self.assertRaisesRegex(OrderError, "不能封禁自己"):
            self.orders.set_user_status(self.admin_id, self.admin_id, False)

    def test_stats_and_operation_logs(self) -> None:
        self.cart.add_item(self.customer_id, self.duck, 1)
        order = self.orders.create_order(self.customer_id, self.address_id)
        self.orders.pay_order(self.customer_id, order.id)
        stats = self.orders.stats()
        self.assertEqual(stats["orders"], 1)
        self.assertAlmostEqual(stats["revenue"], 30.0)
        self.assertGreaterEqual(stats["users"], 5)
        logs = self.orders.operation_logs()
        self.assertGreaterEqual(len(logs), 2)
        self.assertTrue(any(log["action"] == "pay_order" for log in logs))

    def test_pending_after_sales_count(self) -> None:
        self.cart.add_item(self.customer_id, self.duck, 1)
        order = self.orders.create_order(self.customer_id, self.address_id)
        self.orders.pay_order(self.customer_id, order.id)
        self.orders.accept_order(self.merchant_id, order.id)
        self.orders.prepare_order(self.merchant_id, order.id)
        self.orders.grab_delivery(self.user_id("courier"), order.id)
        self.orders.pickup_order(self.user_id("courier"), order.id)
        self.orders.deliver_order(self.user_id("courier"), order.id)
        self.orders.request_after_sales(self.customer_id, order.id, "餐品洒漏")
        self.assertEqual(self.orders.stats()["after_sales"], 1)


if __name__ == "__main__":
    unittest.main()
