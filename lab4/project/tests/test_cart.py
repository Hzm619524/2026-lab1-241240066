"""Tests for shopping cart behavior and fee calculation."""

from __future__ import annotations

import unittest

from app.services.auth_service import AuthService
from app.services.cart_service import CartError, CartService
from tests.support import DbTestCase


class CartServiceTest(DbTestCase):
    """Cart add/update/remove and single-store rules."""

    def setUp(self) -> None:
        super().setUp()
        self.cart = CartService(self.db)
        self.customer_id = int(
            self.db.query_one("SELECT id FROM users WHERE username = 'customer'")["id"]
        )
        self.duck = self.sku_id("金陵盐水鸭", "中份")
        self.rice_ball = self.sku_id("赤豆元宵", "大杯")
        self.salad = self.sku_id("鸡胸肉沙拉", "标准")
        self.cake = self.sku_id("桂花糕", "盒装")

    def test_empty_cart(self) -> None:
        view = self.cart.get_cart(self.customer_id)
        self.assertEqual(view.count, 0)
        self.assertEqual(view.total_amount, 0)
        self.assertEqual(view.store_name, "")

    def test_add_item_and_fees(self) -> None:
        self.cart.add_item(self.customer_id, self.duck, 1)
        view = self.cart.get_cart(self.customer_id)
        self.assertEqual(view.count, 1)
        self.assertEqual(view.store_name, "金陵风味")
        self.assertAlmostEqual(view.items_amount, 26.0)
        self.assertAlmostEqual(view.packaging_fee, 1.0)
        self.assertAlmostEqual(view.delivery_fee, 3.0)
        self.assertAlmostEqual(view.total_amount, 30.0)

    def test_add_same_item_merges_quantity(self) -> None:
        self.cart.add_item(self.customer_id, self.duck, 1)
        self.cart.add_item(self.customer_id, self.duck, 1)
        view = self.cart.get_cart(self.customer_id)
        self.assertEqual(view.count, 2)
        self.assertAlmostEqual(view.lines[0].subtotal, 52.0)
        self.assertAlmostEqual(view.total_amount, 56.0)

    def test_add_second_dish_same_store(self) -> None:
        self.cart.add_item(self.customer_id, self.duck, 1)
        self.cart.add_item(self.customer_id, self.rice_ball, 1)
        view = self.cart.get_cart(self.customer_id)
        self.assertEqual(view.count, 2)
        self.assertAlmostEqual(view.items_amount, 34.0)
        self.assertAlmostEqual(view.total_amount, 38.0)

    def test_cross_store_is_rejected(self) -> None:
        self.cart.add_item(self.customer_id, self.duck, 1)
        with self.assertRaisesRegex(CartError, "只能选择一家店铺"):
            self.cart.add_item(self.customer_id, self.cake, 1)

    def test_resting_store_is_rejected(self) -> None:
        with self.assertRaisesRegex(CartError, "不在营业中"):
            self.cart.add_item(self.customer_id, self.salad, 1)

    def test_stock_limit_is_rejected(self) -> None:
        with self.assertRaisesRegex(CartError, "库存不足"):
            self.cart.add_item(self.customer_id, self.rice_ball, 31)

    def test_update_quantity_and_remove(self) -> None:
        self.cart.add_item(self.customer_id, self.duck, 1)
        self.cart.update_quantity(self.customer_id, self.duck, 3)
        self.assertEqual(self.cart.get_cart(self.customer_id).count, 3)
        self.cart.update_quantity(self.customer_id, self.duck, 0)
        self.assertEqual(self.cart.get_cart(self.customer_id).count, 0)

    def test_new_customer_gets_cart_on_first_add(self) -> None:
        new_user = AuthService(self.db).register_customer(
            "cartuser", "13900002222", "abc123", "abc123"
        )
        self.cart.add_item(new_user.id, self.duck, 1)
        view = self.cart.get_cart(new_user.id)
        self.assertEqual(view.count, 1)
        self.assertEqual(view.store_name, "金陵风味")

    def test_clear(self) -> None:
        self.cart.add_item(self.customer_id, self.duck, 1)
        self.cart.add_item(self.customer_id, self.rice_ball, 1)
        self.cart.clear(self.customer_id)
        self.assertEqual(self.cart.get_cart(self.customer_id).count, 0)


if __name__ == "__main__":
    unittest.main()
