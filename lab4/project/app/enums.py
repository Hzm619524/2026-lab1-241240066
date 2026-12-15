"""Domain enumerations shared by services, repositories and the UI."""

from __future__ import annotations

from enum import Enum


class RoleCode(str, Enum):
    """Role codes stored in the ``roles`` table."""

    CUSTOMER = "customer"
    MERCHANT = "merchant"
    COURIER = "courier"
    ADMIN = "admin"


ROLE_LABELS = {
    RoleCode.CUSTOMER.value: "顾客",
    RoleCode.MERCHANT.value: "商家",
    RoleCode.COURIER.value: "配送员",
    RoleCode.ADMIN.value: "管理员",
}


class UserStatus(str, Enum):
    """Account states."""

    ACTIVE = "ACTIVE"
    DISABLED = "DISABLED"


class StoreAuditStatus(str, Enum):
    """Store audit states."""

    PENDING = "待审核"
    APPROVED = "已通过"
    REJECTED = "已驳回"


class BusinessStatus(str, Enum):
    """Store business states."""

    OPEN = "营业中"
    RESTING = "休息中"
    CLOSED = "停业"


class OrderStatus(str, Enum):
    """The nine order states defined in Lab 2."""

    PENDING_PAYMENT = "待支付"
    PENDING_ACCEPT = "待接单"
    PREPARING = "备餐中"
    PENDING_PICKUP = "待取餐"
    DELIVERING = "配送中"
    DELIVERY_EXCEPTION = "配送异常"
    COMPLETED = "已完成"
    CANCELLED = "已取消"
    REFUNDED = "已退款"


class PaymentStatus(str, Enum):
    """Payment states."""

    PENDING = "待支付"
    SUCCESS = "支付成功"
    FAILED = "支付失败"


class RefundStatus(str, Enum):
    """Refund states."""

    PENDING = "处理中"
    SUCCESS = "已退款"
    REJECTED = "已驳回"


class DeliveryStatus(str, Enum):
    """Delivery states."""

    WAITING = "待抢单"
    PICKED_UP = "已取餐"
    DELIVERING = "配送中"
    COMPLETED = "已送达"
    EXCEPTION = "配送异常"


class AfterSalesStatus(str, Enum):
    """After-sales case states."""

    PENDING = "处理中"
    APPROVED = "已同意"
    REJECTED = "已驳回"


class DishStatus(str, Enum):
    """Dish states."""

    ON_SALE = "在售"
    OFF_SALE = "下架"


class SKUStatus(str, Enum):
    """SKU states."""

    ON_SALE = "在售"
    SOLD_OUT = "售罄"
    OFF_SALE = "下架"
