"""Customer-facing store and menu use cases."""

from __future__ import annotations

from dataclasses import dataclass

from app.db import Database
from app.models import Category, Store
from app.repositories.catalog_repo import CatalogRepository


@dataclass(frozen=True, slots=True)
class CatalogItem:
    """One purchasable SKU with its dish and category context."""

    dish_id: int
    dish_name: str
    description: str
    category_name: str
    sku_id: int
    spec_name: str
    price: float
    stock: int
    unlimited: bool
    status: str = "在售"

    @property
    def sold_out(self) -> bool:
        """True when the SKU cannot currently be purchased."""
        return self.status != "在售" or (not self.unlimited and self.stock <= 0)


class CatalogService:
    """Read store lists, categories and dish/SKU rows."""

    def __init__(self, db: Database) -> None:
        self.repo = CatalogRepository(db)

    def list_stores(self, search: str = "", only_open: bool = False) -> list[Store]:
        """Return approved stores for the browse page."""
        return self.repo.list_stores(search, only_open)

    def get_store(self, store_id: int) -> Store | None:
        """Return a single store."""
        return self.repo.get_store(store_id)

    def categories(self, store_id: int) -> list[Category]:
        """Return a store's categories."""
        return self.repo.list_categories(store_id)

    def items(self, store_id: int) -> list[CatalogItem]:
        """Return all on-sale SKUs for a store."""
        items = []
        for row in self.repo.list_catalog_rows(store_id):
            items.append(
                CatalogItem(
                    dish_id=row["dish_id"],
                    dish_name=row["dish_name"],
                    description=row["description"],
                    category_name=row["category_name"],
                    sku_id=row["sku_id"],
                    spec_name=row["spec_name"],
                    price=float(row["price"]),
                    stock=int(row["stock"]),
                    unlimited=bool(row["unlimited"]),
                    status=row["sku_status"],
                )
            )
        return items

    def store_detail(
        self,
        store_id: int,
    ) -> tuple[Store | None, list[Category], list[CatalogItem]]:
        """Return the store, categories and items used by the detail page."""
        return self.get_store(store_id), self.categories(store_id), self.items(store_id)
