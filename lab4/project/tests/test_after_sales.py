"""Tests for independent after-sales cases and refunds."""

from __future__ import annotations

import unittest

from app.services.cart_service import CartService
from app.services.order_service import OrderError, OrderService
from tests.support import DbTestCase


class AfterSalesServiceTest(DbTestCase):
    """Completed orders can have an independent after-sales case."""

    def setUp(self) -> None:
        super().setUp()
        self.orders = OrderService(self.db)
        self.cart = CartService(self.db)
        self.customer_id = self.user_id("customer")
        self.merchant_id = self.user_id("merchant")
        self.courier_id = self.user_id("courier")
        self.admin_id = self.user_id("admin")
        self.address_id = self.address_id(self.customer_id)
        self.duck = self.sku_id("金陵盐水鸭", "中份")

    def _completed_order(self):
        self.cart.add_item(self.customer_id, self.duck, 1)
        order = self.orders.create_order(self.customer_id, self.address_id)
        self.orders.pay_order(self.customer_id, order.id)
        self.orders.accept_order(self.merchant_id, order.id)
        self.orders.prepare_order(self.merchant_id, order.id)
        self.orders.grab_delivery(self.courier_id, order.id)
        self.orders.pickup_order(self.courier_id, order.id)
        self.orders.deliver_order(self.courier_id, order.id)
        return order

    def test_request_after_sales(self) -> None:
        order = self._completed_order()
        self.orders.request_after_sales(self.customer_id, order.id, "餐品洒漏")
        cases = self.orders.after_sales_list()
        self.assertEqual(len(cases), 1)
        self.assertEqual(cases[0].order_id, order.id)
        self.assertEqual(cases[0].status, "处理中")

    def test_active_case_cannot_be_duplicated(self) -> None:
        order = self._completed_order()
        self.orders.request_after_sales(self.customer_id, order.id, "餐品洒漏")
        with self.assertRaisesRegex(OrderError, "已有处理中的售后单"):
            self.orders.request_after_sales(self.customer_id, order.id, "再次申请")

    def test_only_completed_order_can_request(self) -> None:
        self.cart.add_item(self.customer_id, self.duck, 1)
        order = self.orders.create_order(self.customer_id, self.address_id)
        with self.assertRaisesRegex(OrderError, "只有已完成订单"):
            self.orders.request_after_sales(self.customer_id, order.id, "测试")

    def test_approve_after_sales_creates_refund_without_changing_order(self) -> None:
        order = self._completed_order()
        self.orders.request_after_sales(self.customer_id, order.id, "餐品洒漏")
        case = self.orders.after_sales_list()[0]
        self.orders.review_after_sales(self.admin_id, case.id, True, "同意")
        reviewed = self.orders.after_sales_list()[0]
        self.assertEqual(reviewed.status, "已同意")
        self.assertEqual(self.orders.get_order(order.id).status, "已完成")
        refund = self.db.query_one("SELECT * FROM refunds WHERE order_id = ?", (order.id,))
        self.assertIsNotNone(refund)
        self.assertEqual(refund["status"], "已退款")

    def test_reject_after_sales_does_not_refund(self) -> None:
        order = self._completed_order()
        self.orders.request_after_sales(self.customer_id, order.id, "口味不符")
        case = self.orders.after_sales_list()[0]
        self.orders.review_after_sales(self.admin_id, case.id, False, "不符合退款条件")
        reviewed = self.orders.after_sales_list()[0]
        self.assertEqual(reviewed.status, "已驳回")
        self.assertIsNone(
            self.db.query_one("SELECT 1 FROM refunds WHERE order_id = ?", (order.id,))
        )


if __name__ == "__main__":
    unittest.main()
