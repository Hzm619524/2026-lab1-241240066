# 金陵风味 · 外卖点餐与配送系统（Lab 4 项目副本）

本实验三代码位于实验一仓库：

```text
https://github.com/Hzm619524/2026-lab1-241240066
```

仓库内路径为 `lab3/`，与 `lab1/`、`lab2/` 连续管理。

软件工程实验三的前两阶段原型：**Python + SQLite + Tkinter**。

当前阶段完成：

- SQLite 数据库建表与演示数据；
- 用户、角色、RBAC 多对多关系；
- 顾客/商家/配送员/管理员演示账号；
- 登录、角色选择、封禁校验；
- 顾客自助注册；
- 登录后的角色工作台入口；
- **顾客店铺浏览与关键词搜索**；
- **店铺分类、菜品、SKU、价格、库存、售罄展示**；
- **购物车：加购、数量增减、删除、清空、单店限制、费用计算**；
- **收货地址：列表、新增、手机号/必填校验**；
- **下单、价格/地址快照、库存预占、模拟支付**；
- **顾客订单：支付、取消、订单详情、申请售后**；
- **商家：接单/拒单/出餐、菜品库存与售罄**；
- **配送员：配送池抢单、取餐、送达、异常上报**；
- **平台：店铺审核、用户封禁/解封、售后仲裁、配送异常仲裁、统计、操作日志**；
- **74 个单元测试**。

## 运行环境

- Python 3.11+
- Tkinter（Python 官方 Windows 安装包自带）
- 无第三方运行时依赖

## 运行

```powershell
cd lab3
python main.py
```

首次运行会自动创建 `data/app.db` 并插入演示数据；删除该文件可重置数据库。

## 演示账号

密码均为 `123456`：

| 用户名 | 角色 |
|---|---|
| `customer` | 顾客 |
| `merchant` | 商家 |
| `courier` | 配送员 |
| `admin` | 管理员 |
| `demo` | 四个角色都有 |

登录时可以切换角色；`demo` 账号适合演示多角色入口。

## 测试

```powershell
python -m unittest discover -s tests -v
```

也兼容 pytest：

```powershell
python -m pytest
```

测试会在 `data/` 下创建临时数据库并在结束后删除，不会影响 `app.db`。

## 界面预览

登录页：

![登录页](docs/login_preview.png)

登录后按角色进入工作台；顾客默认进入店铺浏览。

店铺浏览：

![店铺浏览](docs/store_browse_preview.png)

店铺菜单与 SKU：

![店铺菜单](docs/store_detail_preview.png)

购物车与地址：

![购物车](docs/cart_preview.png)

![地址管理](docs/address_preview.png)

顾客订单与售后：

![顾客订单](docs/customer_orders_preview.png)

商家订单处理：

![商家订单](docs/merchant_orders_preview.png)

配送员工作台：

![配送员](docs/courier_preview.png)

平台管理后台：

![管理员](docs/admin_preview.png)

## 目录结构

```text
lab3/
├── main.py
├── app/
│   ├── config.py          # 路径、标题、默认密码
│   ├── db.py              # SQLite 建表、种子数据
│   ├── enums.py           # 角色、订单状态等枚举
│   ├── models.py          # 领域 dataclass
│   ├── security.py        # PBKDF2 密码哈希、输入校验
│   ├── repositories/
│   │   ├── user_repo.py   # 用户/角色持久化
│   │   └── catalog_repo.py# 店铺/菜单/SKU 查询
│   ├── services/
│   │   ├── auth_service.py    # 登录、注册、改密
│   │   ├── catalog_service.py # 店铺浏览与菜单
│   │   ├── cart_service.py    # 购物车与费用
│   │   ├── address_service.py # 收货地址
│   │   └── order_service.py   # 订单/支付/配送/售后/管理员
│   └── ui/
│       ├── login_window.py    # 登录 + 注册对话框
│       ├── main_window.py     # 角色工作台与页面导航
│       ├── customer_views.py  # 店铺/菜单/购物车/地址界面
│       └── order_views.py     # 订单/商家/配送员/管理员界面
├── tests/
│   ├── support.py
│   ├── test_auth.py
│   ├── test_catalog.py
│   ├── test_cart.py
│   ├── test_address.py
│   ├── test_order.py
│   ├── test_fulfillment.py
│   ├── test_after_sales.py
│   └── test_admin.py
└── data/                  # 运行时数据库（不提交）
```

## 数据库

已建表：

```text
roles, users, user_roles, stores, store_staff, categories, dishes, skus,
addresses, carts, cart_items, orders, order_items, payments, refunds,
deliveries, after_sales, operation_logs, system_config
```

种子数据包括 3 家店铺、8 个菜品、11 个 SKU，以及金陵风味、轻食小馆、金陵糕点等演示菜单。

## 下一阶段

主要业务功能已经闭环。后续可继续补充：

1. 15 分钟支付超时、5 分钟接单超时、24 小时自动确认等定时任务；
2. 站内通知/消息中心；
3. 更完整的异常分支、并发压测与界面打磨；
4. 实验三报告、Git 远程展示和提交压缩包。

## 说明

本项目为课程原型，支付为模拟支付，不接入真实支付渠道；密码哈希使用标准库 PBKDF2-HMAC-SHA256。

