"""SQLite connection, schema creation and demonstration seed data."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from app.config import DB_PATH, DEFAULT_PASSWORD
from app.security import hash_password

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS roles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    phone TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'ACTIVE',
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS user_roles (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role_id INTEGER NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    PRIMARY KEY (user_id, role_id)
);

CREATE TABLE IF NOT EXISTS stores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    merchant_id INTEGER NOT NULL REFERENCES users(id),
    name TEXT NOT NULL,
    phone TEXT NOT NULL,
    address TEXT NOT NULL,
    category TEXT NOT NULL,
    audit_status TEXT NOT NULL DEFAULT '待审核',
    business_status TEXT NOT NULL DEFAULT '休息中',
    delivery_radius INTEGER NOT NULL DEFAULT 3000,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS store_staff (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    store_id INTEGER NOT NULL REFERENCES stores(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    permissions TEXT NOT NULL DEFAULT 'ALL',
    UNIQUE (store_id, user_id)
);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    store_id INTEGER NOT NULL REFERENCES stores(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    sort INTEGER NOT NULL DEFAULT 0,
    UNIQUE (store_id, name)
);

CREATE TABLE IF NOT EXISTS dishes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    store_id INTEGER NOT NULL REFERENCES stores(id) ON DELETE CASCADE,
    category_id INTEGER NOT NULL REFERENCES categories(id),
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT '在售'
);

CREATE TABLE IF NOT EXISTS skus (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dish_id INTEGER NOT NULL REFERENCES dishes(id) ON DELETE CASCADE,
    spec_name TEXT NOT NULL,
    price REAL NOT NULL CHECK (price >= 0),
    stock INTEGER NOT NULL DEFAULT 0 CHECK (stock >= 0),
    daily_stock INTEGER NOT NULL DEFAULT 0 CHECK (daily_stock >= 0),
    unlimited INTEGER NOT NULL DEFAULT 0 CHECK (unlimited IN (0, 1)),
    status TEXT NOT NULL DEFAULT '在售',
    UNIQUE (dish_id, spec_name)
);

CREATE TABLE IF NOT EXISTS addresses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    receiver TEXT NOT NULL,
    phone TEXT NOT NULL,
    province TEXT NOT NULL,
    city TEXT NOT NULL,
    district TEXT NOT NULL,
    detail TEXT NOT NULL,
    tag TEXT NOT NULL DEFAULT '学校'
);

CREATE TABLE IF NOT EXISTS carts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS cart_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cart_id INTEGER NOT NULL REFERENCES carts(id) ON DELETE CASCADE,
    sku_id INTEGER NOT NULL REFERENCES skus(id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    price_snapshot REAL NOT NULL CHECK (price_snapshot >= 0),
    UNIQUE (cart_id, sku_id)
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_no TEXT NOT NULL UNIQUE,
    customer_id INTEGER NOT NULL REFERENCES users(id),
    store_id INTEGER NOT NULL REFERENCES stores(id),
    address_snapshot TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT '待支付',
    items_amount REAL NOT NULL CHECK (items_amount >= 0),
    packaging_fee REAL NOT NULL DEFAULT 0 CHECK (packaging_fee >= 0),
    delivery_fee REAL NOT NULL DEFAULT 0 CHECK (delivery_fee >= 0),
    total_amount REAL NOT NULL CHECK (total_amount >= 0),
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    paid_at TEXT,
    completed_at TEXT,
    version INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    sku_id INTEGER NOT NULL REFERENCES skus(id),
    dish_name TEXT NOT NULL,
    spec_name TEXT NOT NULL,
    unit_price REAL NOT NULL CHECK (unit_price >= 0),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    packaging_fee REAL NOT NULL DEFAULT 0 CHECK (packaging_fee >= 0),
    subtotal REAL NOT NULL CHECK (subtotal >= 0)
);

CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    payment_no TEXT NOT NULL UNIQUE,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    amount REAL NOT NULL CHECK (amount >= 0),
    status TEXT NOT NULL DEFAULT '待支付',
    paid_at TEXT
);

CREATE TABLE IF NOT EXISTS refunds (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    refund_no TEXT NOT NULL UNIQUE,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    amount REAL NOT NULL CHECK (amount >= 0),
    reason TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT '处理中',
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS deliveries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    delivery_no TEXT NOT NULL UNIQUE,
    order_id INTEGER NOT NULL UNIQUE REFERENCES orders(id),
    courier_id INTEGER REFERENCES users(id),
    status TEXT NOT NULL DEFAULT '待抢单',
    picked_at TEXT,
    delivered_at TEXT
);

CREATE TABLE IF NOT EXISTS after_sales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    after_sales_no TEXT NOT NULL UNIQUE,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    customer_id INTEGER NOT NULL REFERENCES users(id),
    reason TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT '处理中',
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS operation_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    operator_id INTEGER NOT NULL REFERENCES users(id),
    role TEXT NOT NULL,
    action TEXT NOT NULL,
    object_type TEXT NOT NULL,
    object_id INTEGER NOT NULL,
    before_status TEXT NOT NULL DEFAULT '',
    after_status TEXT NOT NULL DEFAULT '',
    remark TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS system_config (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS ix_stores_merchant ON stores(merchant_id);
CREATE INDEX IF NOT EXISTS ix_dishes_store ON dishes(store_id);
CREATE INDEX IF NOT EXISTS ix_skus_dish ON skus(dish_id);
CREATE INDEX IF NOT EXISTS ix_orders_customer ON orders(customer_id);
CREATE INDEX IF NOT EXISTS ix_orders_store ON orders(store_id);
CREATE INDEX IF NOT EXISTS ix_orders_status ON orders(status);
CREATE INDEX IF NOT EXISTS ix_order_items_order ON order_items(order_id);
CREATE INDEX IF NOT EXISTS ix_payments_order ON payments(order_id);
CREATE INDEX IF NOT EXISTS ix_refunds_order ON refunds(order_id);
CREATE INDEX IF NOT EXISTS ix_after_sales_order ON after_sales(order_id);
CREATE UNIQUE INDEX IF NOT EXISTS ux_after_sales_active
    ON after_sales(order_id) WHERE status = '处理中';
CREATE INDEX IF NOT EXISTS ix_delivery_courier ON deliveries(courier_id);
CREATE INDEX IF NOT EXISTS ix_logs_operator ON operation_logs(operator_id);
CREATE INDEX IF NOT EXISTS ix_logs_object ON operation_logs(object_type, object_id);
"""


class Database:
    """Small SQLite helper used by repositories and services."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path is not None else DB_PATH

    def connect(self) -> sqlite3.Connection:
        """Open a connection with foreign keys and row access enabled."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def initialize(self) -> None:
        """Create the schema and insert demo data when the database is empty."""
        conn = self.connect()
        try:
            conn.executescript(SCHEMA)
            self.seed(conn)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def seed(self, conn: sqlite3.Connection) -> None:
        """Insert roles, demo accounts, stores, dishes, SKUs and config."""
        if conn.execute("SELECT COUNT(*) FROM roles").fetchone()[0]:
            return

        role_ids: dict[str, int] = {}
        for code, name in (
            ("customer", "顾客"),
            ("merchant", "商家"),
            ("courier", "配送员"),
            ("admin", "管理员"),
        ):
            cursor = conn.execute("INSERT INTO roles(code, name) VALUES (?, ?)", (code, name))
            role_ids[code] = int(cursor.lastrowid)

        users = (
            ("customer", "13800000001", ["customer"]),
            ("merchant", "13800000002", ["merchant"]),
            ("courier", "13800000003", ["courier"]),
            ("admin", "13800000004", ["admin"]),
            ("demo", "13800000005", ["customer", "merchant", "courier", "admin"]),
        )
        user_ids: dict[str, int] = {}
        password_hash = hash_password(DEFAULT_PASSWORD)
        for username, phone, roles in users:
            cursor = conn.execute(
                "INSERT INTO users(username, phone, password_hash) VALUES (?, ?, ?)",
                (username, phone, password_hash),
            )
            user_id = int(cursor.lastrowid)
            user_ids[username] = user_id
            for role_code in roles:
                conn.execute(
                    "INSERT INTO user_roles(user_id, role_id) VALUES (?, ?)",
                    (user_id, role_ids[role_code]),
                )

        merchant_id = user_ids["merchant"]
        customer_id = user_ids["customer"]
        stores = (
            ("金陵风味", "025-88880001", "南京市栖霞区仙林大道 163 号", "金陵小吃", "已通过", "营业中", 3000),
            ("轻食小馆", "025-88880002", "南京市栖霞区学津路 8 号", "轻食", "已通过", "休息中", 2500),
            ("金陵糕点", "025-88880003", "南京市栖霞区仙林大道 163 号", "烘焙", "已通过", "营业中", 2000),
        )
        store_ids: dict[str, int] = {}
        for name, phone, address, category, audit, business, radius in stores:
            cursor = conn.execute(
                """
                INSERT INTO stores(merchant_id, phone, name, address, category,
                                   audit_status, business_status, delivery_radius)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (merchant_id, phone, name, address, category, audit, business, radius),
            )
            store_id = int(cursor.lastrowid)
            store_ids[name] = store_id
            conn.execute(
                "INSERT INTO store_staff(store_id, user_id, permissions) VALUES (?, ?, 'ALL')",
                (store_id, merchant_id),
            )
            for sort, category_name in enumerate(("热销", "主食", "饮品")):
                conn.execute(
                    "INSERT INTO categories(store_id, name, sort) VALUES (?, ?, ?)",
                    (store_id, category_name, sort),
                )

        category_ids: dict[tuple[str, str], int] = {}
        for store_name, store_id in store_ids.items():
            rows = conn.execute(
                "SELECT id, name FROM categories WHERE store_id = ?", (store_id,)
            ).fetchall()
            for row in rows:
                category_ids[(store_name, row["name"])] = int(row["id"])

        dish_data = (
            ("金陵风味", "热销", "金陵盐水鸭", "南京传统盐水鸭，咸鲜入味", (
                ("小份", 22.0, 20), ("中份", 26.0, 15), ("大份", 28.0, 10)
            )),
            ("金陵风味", "主食", "鸭血粉丝汤", "鸭血、鸭肠、豆腐果配红薯粉丝", (
                ("小份", 20.0, 25), ("大份", 26.0, 20)
            )),
            ("金陵风味", "主食", "小笼包套餐", "鲜肉小笼包配例汤", (
                ("标准", 32.0, 18),
            )),
            ("金陵风味", "饮品", "赤豆元宵", "桂花赤豆元宵，软糯香甜", (
                ("大杯", 8.0, 30),
            )),
            ("轻食小馆", "热销", "鸡胸肉沙拉", "低温鸡胸、生菜与油醋汁", (
                ("标准", 28.0, 20),
            )),
            ("轻食小馆", "主食", "全麦三明治", "全麦面包、鸡蛋与鸡胸肉", (
                ("标准", 18.0, 20),
            )),
            ("金陵糕点", "热销", "桂花糕", "南京传统桂花糕", (
                ("盒装", 12.0, 25),
            )),
            ("金陵糕点", "饮品", "赤豆元宵", "桂花赤豆元宵", (
                ("大杯", 8.0, 20),
            )),
        )
        for store_name, category_name, dish_name, description, specs in dish_data:
            cursor = conn.execute(
                """
                INSERT INTO dishes(store_id, category_id, name, description, status)
                VALUES (?, ?, ?, ?, '在售')
                """,
                (
                    store_ids[store_name],
                    category_ids[(store_name, category_name)],
                    dish_name,
                    description,
                ),
            )
            dish_id = int(cursor.lastrowid)
            for spec_name, price, stock in specs:
                conn.execute(
                    """
                    INSERT INTO skus(dish_id, spec_name, price, stock, daily_stock, unlimited)
                    VALUES (?, ?, ?, ?, ?, 0)
                    """,
                    (dish_id, spec_name, price, stock, stock),
                )

        conn.execute(
            """
            INSERT INTO addresses(customer_id, receiver, phone, province, city, district, detail, tag)
            VALUES (?, '王同学', '13800000001', '江苏省', '南京市', '栖霞区',
                    '仙林大道 163 号南京大学仙林校区', '学校')
            """,
            (customer_id,),
        )
        conn.execute("INSERT INTO carts(customer_id) VALUES (?)", (customer_id,))

        config = (
            ("payment_timeout_minutes", "15", "待支付订单超时取消时间"),
            ("accept_timeout_minutes", "5", "商家接单超时时间"),
            ("no_courier_minutes", "10", "配送池无人接单提醒时间"),
            ("auto_confirm_hours", "24", "送达后自动确认收货时间"),
            ("packaging_fee", "1", "每单打包费"),
            ("delivery_fee", "3", "每单配送费"),
            ("after_sales_days", "7", "完成后可申请售后的天数"),
        )
        conn.executemany(
            "INSERT INTO system_config(key, value, description) VALUES (?, ?, ?)",
            config,
        )

    def query_one(self, sql: str, params: tuple[Any, ...] = ()) -> sqlite3.Row | None:
        """Run a read-only query and return the first row."""
        conn = self.connect()
        try:
            return conn.execute(sql, params).fetchone()
        finally:
            conn.close()

    def query_all(self, sql: str, params: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
        """Run a read-only query and return all rows."""
        conn = self.connect()
        try:
            return conn.execute(sql, params).fetchall()
        finally:
            conn.close()
