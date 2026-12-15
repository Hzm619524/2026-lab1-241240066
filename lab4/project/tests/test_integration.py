"""One end-to-end integration test for the Lab 4 report."""

from __future__ import annotations

import unittest

from app.services.address_service import AddressService
from app.services.auth_service import AuthService
from app.services.cart_service import CartService
from app.services.catalog_service import CatalogService
from app.services.order_service import OrderService
from tests.support import DbTestCase


class EndToEndIntegrationTest(DbTestCase):
    """Customer -> merchant -> courier -> after-sales -> admin refund."""

    def test_full_order_lifecycle(self) -> None:
        auth = AuthService(self.db)
        catalog = CatalogService(self.db)
        cart = CartService(self.db)
        addresses = AddressService(self.db)
        orders = OrderService(self.db)

        customer = auth.register_customer(
            "integration", "13900009999", "abc123", "abc123"
        )
        address = addresses.add_address(
            customer.id,
            "王同学",
            "13900009999",
            "江苏省",
            "南京市",
            "栖霞区",
            "仙林大道 163 号南京大学仙林校区",
        )
        store = catalog.list_stores("金陵风味")[0]
        item = next(item for item in catalog.items(store.id) if item.sku_id)
        cart.add_item(customer.id, item.sku_id, 1)
        order = orders.create_order(customer.id, address.id)
        orders.pay_order(customer.id, order.id)

        merchant_id = self.user_id("merchant")
        courier_id = self.user_id("courier")
        admin_id = self.user_id("admin")
        orders.accept_order(merchant_id, order.id)
        orders.prepare_order(merchant_id, order.id)
        orders.grab_delivery(courier_id, order.id)
        orders.pickup_order(courier_id, order.id)
        orders.deliver_order(courier_id, order.id)
        self.assertEqual(orders.get_order(order.id).status, "已完成")

        orders.request_after_sales(customer.id, order.id, "集成测试售后")
        case = orders.after_sales_list()[0]
        orders.review_after_sales(admin_id, case.id, True, "同意退款")
        self.assertEqual(orders.after_sales_list()[0].status, "已同意")
        self.assertEqual(orders.get_order(order.id).status, "已完成")
        refund = self.db.query_one(
            "SELECT * FROM refunds WHERE order_id = ?", (order.id,)
        )
        self.assertIsNotNone(refund)
        self.assertEqual(refund["status"], "已退款")


if __name__ == "__main__":
    unittest.main()
