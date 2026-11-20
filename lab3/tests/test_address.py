"""Tests for customer address management."""

from __future__ import annotations

import unittest

from app.services.address_service import AddressError, AddressService
from tests.support import DbTestCase


class AddressServiceTest(DbTestCase):
    """Seeded address, add and validation cases."""

    def setUp(self) -> None:
        super().setUp()
        self.addresses = AddressService(self.db)
        self.customer_id = int(
            self.db.query_one("SELECT id FROM users WHERE username = 'customer'")["id"]
        )

    def test_seed_has_default_address(self) -> None:
        addresses = self.addresses.list_addresses(self.customer_id)
        self.assertEqual(len(addresses), 1)
        self.assertEqual(addresses[0].receiver, "王同学")
        self.assertIn("南京大学仙林校区", addresses[0].detail)

    def test_default_address(self) -> None:
        address = self.addresses.default_address(self.customer_id)
        self.assertIsNotNone(address)
        assert address is not None
        self.assertEqual(address.city, "南京市")
        self.assertIn("王同学", AddressService.format_address(address))

    def test_add_address(self) -> None:
        created = self.addresses.add_address(
            customer_id=self.customer_id,
            receiver="李同学",
            phone="13900003333",
            province="江苏省",
            city="南京市",
            district="栖霞区",
            detail="仙林大道 163 号南京大学仙林校区 2 栋",
            tag="宿舍",
        )
        self.assertEqual(created.receiver, "李同学")
        self.assertEqual(len(self.addresses.list_addresses(self.customer_id)), 2)

    def test_invalid_phone_is_rejected(self) -> None:
        with self.assertRaisesRegex(AddressError, "手机号格式不正确"):
            self.addresses.add_address(
                self.customer_id, "李同学", "123", "江苏省", "南京市", "栖霞区", "仙林大道"
            )

    def test_empty_receiver_is_rejected(self) -> None:
        with self.assertRaisesRegex(AddressError, "请填写收货人"):
            self.addresses.add_address(
                self.customer_id, " ", "13900003333", "江苏省", "南京市", "栖霞区", "仙林大道"
            )

    def test_empty_detail_is_rejected(self) -> None:
        with self.assertRaisesRegex(AddressError, "请填写详细地址"):
            self.addresses.add_address(
                self.customer_id, "李同学", "13900003333", "江苏省", "南京市", "栖霞区", " "
            )


if __name__ == "__main__":
    unittest.main()
