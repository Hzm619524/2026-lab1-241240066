"""Tests for store, menu and SKU catalog queries."""

from __future__ import annotations

import unittest

from app.services.catalog_service import CatalogService
from tests.support import DbTestCase


class CatalogServiceTest(DbTestCase):
    """Catalog filtering and store detail data."""

    def setUp(self) -> None:
        super().setUp()
        self.catalog = CatalogService(self.db)

    def test_list_all_approved_stores(self) -> None:
        stores = self.catalog.list_stores()
        self.assertEqual(
            [store.name for store in stores],
            ["金陵风味", "金陵糕点", "轻食小馆"],
        )

    def test_search_by_name_and_category(self) -> None:
        self.assertEqual(
            [store.name for store in self.catalog.list_stores("金陵")],
            ["金陵风味", "金陵糕点"],
        )
        self.assertEqual(
            [store.name for store in self.catalog.list_stores("轻食")],
            ["轻食小馆"],
        )

    def test_only_open_filter(self) -> None:
        stores = self.catalog.list_stores(only_open=True)
        self.assertEqual([store.name for store in stores], ["金陵风味", "金陵糕点"])
        self.assertTrue(all(store.business_status == "营业中" for store in stores))

    def test_store_detail_has_categories_and_skus(self) -> None:
        store = self.catalog.list_stores("金陵风味")[0]
        detail_store, categories, items = self.catalog.store_detail(store.id)
        self.assertIsNotNone(detail_store)
        self.assertEqual([category.name for category in categories], ["热销", "主食", "饮品"])
        self.assertEqual(len(items), 7)
        self.assertTrue(any(item.dish_name == "金陵盐水鸭" for item in items))
        self.assertTrue(any(item.sku_id for item in items))

    def test_sold_out_is_derived_from_stock(self) -> None:
        store = self.catalog.list_stores("金陵风味")[0]
        items = self.catalog.items(store.id)
        item = next(item for item in items if item.spec_name == "小份")
        target_sku = item.sku_id
        self.assertFalse(item.sold_out)
        conn = self.db.connect()
        try:
            conn.execute("UPDATE skus SET stock = 0 WHERE id = ?", (target_sku,))
            conn.commit()
        finally:
            conn.close()
        refreshed = next(
            item for item in self.catalog.items(store.id) if item.sku_id == target_sku
        )
        self.assertTrue(refreshed.sold_out)


if __name__ == "__main__":
    unittest.main()
