# 金陵风味 · 外卖点餐与配送系统（Lab 3）

本实验三代码位于实验一仓库：

```text
https://github.com/Hzm619524/2026-lab1-241240066
```

仓库内路径为 `lab3/`，与 `lab1/`、`lab2/` 连续管理。

软件工程实验三的第一阶段原型：**Python + SQLite + Tkinter**。

当前阶段完成：

- SQLite 数据库建表与演示数据；
- 用户、角色、RBAC 多对多关系；
- 顾客/商家/配送员/管理员演示账号；
- 登录、角色选择、封禁校验；
- 顾客自助注册；
- 登录后的角色工作台入口；
- 12 个认证与种子数据单元测试。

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

登录后的角色工作台：

![角色工作台](docs/main_preview.png)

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
│   │   └── user_repo.py   # 用户/角色持久化
│   ├── services/
│   │   └── auth_service.py# 登录、注册、改密
│   └── ui/
│       ├── login_window.py# 登录 + 注册对话框
│       └── main_window.py # 按角色进入的工作台占位
├── tests/
│   └── test_auth.py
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

按实验三计划继续实现：

1. 店铺浏览、菜品与 SKU 查询；
2. 购物车与地址；
3. 下单、价格快照、库存预占、模拟支付；
4. 订单状态机；
5. 商家接单/出餐、配送、售后、管理员功能。

## 说明

本项目为课程原型，支付为模拟支付，不接入真实支付渠道；密码哈希使用标准库 PBKDF2-HMAC-SHA256。
