"""Customer address management."""

from __future__ import annotations

from app.db import Database
from app.models import Address
from app.security import validate_phone


class AddressError(Exception):
    """A user-facing address validation error."""


class AddressService:
    """List and create customer delivery addresses."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def list_addresses(self, customer_id: int) -> list[Address]:
        """Return a customer's addresses, newest first."""
        rows = self.db.query_all(
            "SELECT * FROM addresses WHERE customer_id = ? ORDER BY id DESC",
            (customer_id,),
        )
        return [
            Address(
                id=row["id"],
                customer_id=row["customer_id"],
                receiver=row["receiver"],
                phone=row["phone"],
                province=row["province"],
                city=row["city"],
                district=row["district"],
                detail=row["detail"],
                tag=row["tag"],
            )
            for row in rows
        ]

    def default_address(self, customer_id: int) -> Address | None:
        """Return the first address, used as the checkout default."""
        addresses = self.list_addresses(customer_id)
        return addresses[0] if addresses else None

    def add_address(
        self,
        customer_id: int,
        receiver: str,
        phone: str,
        province: str,
        city: str,
        district: str,
        detail: str,
        tag: str = "学校",
    ) -> Address:
        """Create a delivery address after validating required fields."""
        receiver = receiver.strip()
        province = province.strip()
        city = city.strip()
        district = district.strip()
        detail = detail.strip()
        tag = tag.strip() or "学校"
        if not receiver:
            raise AddressError("请填写收货人")
        if len(receiver) > 30:
            raise AddressError("收货人姓名过长")
        try:
            phone = validate_phone(phone)
        except ValueError as exc:
            raise AddressError(str(exc)) from exc
        if not province or not city or not district:
            raise AddressError("请填写省、市、区")
        if not detail:
            raise AddressError("请填写详细地址")
        if len(detail) > 120:
            raise AddressError("详细地址过长")

        conn = self.db.connect()
        try:
            cursor = conn.execute(
                """
                INSERT INTO addresses(customer_id, receiver, phone, province,
                                      city, district, detail, tag)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (customer_id, receiver, phone, province, city, district, detail, tag),
            )
            address_id = int(cursor.lastrowid)
            conn.commit()
        finally:
            conn.close()
        row = self.db.query_one("SELECT * FROM addresses WHERE id = ?", (address_id,))
        if row is None:
            raise RuntimeError("创建地址后无法读取")
        return Address(
            id=row["id"],
            customer_id=row["customer_id"],
            receiver=row["receiver"],
            phone=row["phone"],
            province=row["province"],
            city=row["city"],
            district=row["district"],
            detail=row["detail"],
            tag=row["tag"],
        )

    @staticmethod
    def format_address(address: Address) -> str:
        """Format an address for compact display."""
        return (
            f"{address.receiver}  {address.phone}\n"
            f"{address.province}{address.city}{address.district}{address.detail}"
        )
