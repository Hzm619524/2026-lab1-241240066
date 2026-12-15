"""Dataclass representations of the core business entities."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class Role:
    """A system role."""

    id: int
    code: str
    name: str


@dataclass(slots=True)
class User:
    """A platform account with one or more roles."""

    id: int
    username: str
    phone: str
    password_hash: str
    status: str
    created_at: str
    roles: list[Role] = field(default_factory=list)

    @property
    def display_name(self) -> str:
        """A short name suitable for the UI."""
        return self.username


@dataclass(slots=True)
class Store:
    """A merchant store."""

    id: int
    merchant_id: int
    name: str
    phone: str
    address: str
    category: str
    audit_status: str
    business_status: str
    delivery_radius: int
    created_at: str = ""


@dataclass(slots=True)
class Category:
    """A menu category inside one store."""

    id: int
    store_id: int
    name: str
    sort: int


@dataclass(slots=True)
class Dish:
    """A dish offered by a store."""

    id: int
    store_id: int
    category_id: int
    name: str
    description: str
    status: str


@dataclass(slots=True)
class SKU:
    """A purchasable specification of a dish."""

    id: int
    dish_id: int
    spec_name: str
    price: float
    stock: int
    daily_stock: int
    unlimited: bool
    status: str


@dataclass(slots=True)
class Address:
    """A customer delivery address."""

    id: int
    customer_id: int
    receiver: str
    phone: str
    province: str
    city: str
    district: str
    detail: str
    tag: str


@dataclass(slots=True)
class CartItem:
    """One line in a customer's cart."""

    id: int
    cart_id: int
    sku_id: int
    quantity: int
    price_snapshot: float


@dataclass(slots=True)
class Order:
    """An order header."""

    id: int
    order_no: str
    customer_id: int
    store_id: int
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


@dataclass(slots=True)
class OrderItem:
    """An immutable order line snapshot."""

    id: int
    order_id: int
    sku_id: int
    dish_name: str
    spec_name: str
    unit_price: float
    quantity: int
    packaging_fee: float
    subtotal: float


@dataclass(slots=True)
class Payment:
    """A simulated payment record."""

    id: int
    payment_no: str
    order_id: int
    amount: float
    status: str
    paid_at: str | None


@dataclass(slots=True)
class Refund:
    """A refund record."""

    id: int
    refund_no: str
    order_id: int
    amount: float
    reason: str
    status: str
    created_at: str


@dataclass(slots=True)
class Delivery:
    """A delivery task."""

    id: int
    delivery_no: str
    order_id: int
    courier_id: int | None
    status: str
    picked_at: str | None
    delivered_at: str | None


@dataclass(slots=True)
class AfterSales:
    """An independent after-sales case."""

    id: int
    after_sales_no: str
    order_id: int
    customer_id: int
    reason: str
    status: str
    created_at: str


@dataclass(slots=True)
class OperationLog:
    """An audit log entry."""

    id: int
    operator_id: int
    role: str
    action: str
    object_type: str
    object_id: int
    before_status: str
    after_status: str
    remark: str
    created_at: str


@dataclass(slots=True)
class SystemConfig:
    """A key-value system configuration entry."""

    key: str
    value: str
    description: str
