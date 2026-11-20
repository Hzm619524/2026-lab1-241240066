"""Tests for merchant fulfillment and courier delivery."""

from __future__ import annotations

import unittest

from app.services.cart_service import CartService
from app.services.catalog_service import CatalogService
from app.services.order_service import OrderService
from tests.support import DbTestCase


class FulfillmentServiceTest(DbTestCase):
    """Merchant accept/prepare and courier pickup/deliver flows."""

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

    def _paid_order(self):
        self.cart.add_item(self.customer_id, self.duck, 1)
        order = self.orders.create_order(self.customer_id, self.address_id)
        self.orders.pay_order(self.customer_id, order.id)
        return order

    def _prepared_order(self):
        order = self._paid_order()
        self.orders.accept_order(self.merchant_id, order.id)
        self.orders.prepare_order(self.merchant_id, order.id)
        return order

    def test_merchant_accept_and_prepare(self) -> None:
        order = self._paid_order()
        self.orders.accept_order(self.merchant_id, order.id)
        self.assertEqual(self.orders.get_order(order.id).status, "备餐中")
        self.orders.prepare_order(self.merchant_id, order.id)
        prepared = self.orders.get_order(order.id)
        self.assertEqual(prepared.status, "待取餐")
        delivery = self.db.query_one("SELECT * FROM deliveries WHERE order_id = ?", (order.id,))
        self.assertIsNotNone(delivery)
        self.assertIsNone(delivery["courier_id"])

    def test_merchant_reject_refunds_and_restores_stock(self) -> None:
        before = int(
            self.db.query_one("SELECT stock FROM skus WHERE id = ?", (self.duck,))["stock"]
        )
        order = self._paid_order()
        self.orders.reject_order(self.merchant_id, order.id, "菜品售罄")
        rejected = self.orders.get_order(order.id)
        self.assertEqual(rejected.status, "已退款")
        refund = self.db.query_one("SELECT * FROM refunds WHERE order_id = ?", (order.id,))
        self.assertIsNotNone(refund)
        stock = int(
            self.db.query_one("SELECT stock FROM skus WHERE id = ?", (self.duck,))["stock"]
        )
        self.assertEqual(stock, before)

    def test_delivery_pool_and_grab(self) -> None:
        order = self._prepared_order()
        pool = self.orders.delivery_pool()
        self.assertEqual([item.id for item in pool], [order.id])
        self.orders.grab_delivery(self.courier_id, order.id)
        self.assertEqual(self.orders.delivery_pool(), [])
        assigned = self.orders.courier_orders(self.courier_id)
        self.assertEqual([item.id for item in assigned], [order.id])

    def test_pickup_and_deliver(self) -> None:
        order = self._prepared_order()
        self.orders.grab_delivery(self.courier_id, order.id)
        self.orders.pickup_order(self.courier_id, order.id)
        self.assertEqual(self.orders.get_order(order.id).status, "配送中")
        self.orders.deliver_order(self.courier_id, order.id)
        completed = self.orders.get_order(order.id)
        self.assertEqual(completed.status, "已完成")
        self.assertIsNotNone(completed.completed_at)
        delivery = self.db.query_one("SELECT * FROM deliveries WHERE order_id = ?", (order.id,))
        self.assertEqual(delivery["status"], "已送达")

    def test_delivery_exception_and_admin_refund(self) -> None:
        order = self._prepared_order()
        self.orders.grab_delivery(self.courier_id, order.id)
        self.orders.pickup_order(self.courier_id, order.id)
        self.orders.report_exception(self.courier_id, order.id, "联系不上顾客")
        exception = self.orders.get_order(order.id)
        self.assertEqual(exception.status, "配送异常")
        self.orders.resolve_exception(self.admin_id, order.id, customer_responsible=False)
        refunded = self.orders.get_order(order.id)
        self.assertEqual(refunded.status, "已退款")
        refund = self.db.query_one("SELECT * FROM refunds WHERE order_id = ?", (order.id,))
        self.assertIsNotNone(refund)

    def test_delivery_exception_customer_responsibility(self) -> None:
        order = self._prepared_order()
        self.orders.grab_delivery(self.courier_id, order.id)
        self.orders.pickup_order(self.courier_id, order.id)
        self.orders.report_exception(self.courier_id, order.id, "地址错误")
        self.orders.resolve_exception(self.admin_id, order.id, customer_responsible=True)
        cancelled = self.orders.get_order(order.id)
        self.assertEqual(cancelled.status, "已取消")
        self.assertIsNone(
            self.db.query_one("SELECT 1 FROM refunds WHERE order_id = ?", (order.id,))
        )


    def test_update_stock_marks_sold_out(self) -> None:
        rows = self.orders.merchant_stock(self.merchant_id)
        target = next(row for row in rows if row["sku_id"] == self.duck)
        self.orders.update_stock(self.merchant_id, int(target["sku_id"]), 0)
        updated = next(
            row
            for row in self.orders.merchant_stock(self.merchant_id)
            if row["sku_id"] == self.duck
        )
        self.assertEqual(updated["status"], "售罄")
        store = CatalogService(self.db).list_stores("金陵风味")[0]
        item = next(
            item
            for item in CatalogService(self.db).items(store.id)
            if item.sku_id == self.duck
        )
        self.assertTrue(item.sold_out)


if __name__ == "__main__":
    unittest.main()
