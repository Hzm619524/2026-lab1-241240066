"""Store, menu and SKU queries for the customer browse pages."""

from __future__ import annotations

import sqlite3

from app.db import Database
from app.models import Category, Store


class CatalogRepository:
    """Read-only catalog queries."""

    def __init__(self, db: Database) -> None:
        self.db = db

    @staticmethod
    def _to_store(row: sqlite3.Row) -> Store:
        return Store(
            id=row["id"],
            merchant_id=row["merchant_id"],
            name=row["name"],
            phone=row["phone"],
            address=row["address"],
            category=row["category"],
            audit_status=row["audit_status"],
            business_status=row["business_status"],
            delivery_radius=row["delivery_radius"],
            created_at=row["created_at"],
        )

    def list_stores(self, search: str = "", only_open: bool = False) -> list[Store]:
        """List approved stores, optionally filtered by keyword and business state."""
        sql = "SELECT * FROM stores WHERE audit_status = '已通过'"
        params: list[object] = []
        keyword = search.strip()
        if keyword:
            like = f"%{keyword}%"
            sql += " AND (name LIKE ? OR category LIKE ? OR address LIKE ?)"
            params.extend([like, like, like])
        if only_open:
            sql += " AND business_status = '营业中'"
        sql += (
            " ORDER BY CASE business_status WHEN '营业中' THEN 0 ELSE 1 END, id"
        )
        conn = self.db.connect()
        try:
            return [self._to_store(row) for row in conn.execute(sql, params).fetchall()]
        finally:
            conn.close()

    def get_store(self, store_id: int) -> Store | None:
        """Return one store by id."""
        row = self.db.query_one("SELECT * FROM stores WHERE id = ?", (store_id,))
        return self._to_store(row) if row else None

    def list_categories(self, store_id: int) -> list[Category]:
        """Return a store's menu categories."""
        rows = self.db.query_all(
            "SELECT * FROM categories WHERE store_id = ? ORDER BY sort, id",
            (store_id,),
        )
        return [
            Category(
                id=row["id"],
                store_id=row["store_id"],
                name=row["name"],
                sort=row["sort"],
            )
            for row in rows
        ]

    def list_catalog_rows(self, store_id: int) -> list[sqlite3.Row]:
        """Return dish/SKU joined rows for a store."""
        return self.db.query_all(
            """
            SELECT d.id AS dish_id, d.name AS dish_name, d.description,
                   d.status AS dish_status, c.name AS category_name, c.sort AS category_sort,
                   s.id AS sku_id, s.spec_name, s.price, s.stock, s.daily_stock,
                   s.unlimited, s.status AS sku_status
            FROM dishes d
            JOIN categories c ON c.id = d.category_id
            JOIN skus s ON s.dish_id = d.id
            WHERE d.store_id = ? AND d.status = '在售'
              AND s.status IN ('在售', '售罄')
            ORDER BY c.sort, d.id, s.price
            """,
            (store_id,),
        )
