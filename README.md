# 软件工程实验（241240066 贺子铭）

本仓库按课程实验顺序连续管理：

| 实验 | 内容 | 位置 |
|---|---|---|
| 实验一 | 需求获取与分析 | 仓库根目录：`requirements.md`、`report.pdf`、`chat.txt` |
| 实验二 | 软件设计与建模 | `lab2/`：8 张 UML、10 张 UI、实验报告 |
| 实验三 | 软件实现与构建 | `lab3/`：Python + SQLite + Tkinter 原型 |

## 实验三当前进度

- SQLite 数据库建表与种子数据；
- 用户、角色、RBAC、登录、注册、封禁校验；
- 顾客店铺浏览、菜品/SKU、购物车、收货地址；
- 下单、模拟支付、订单状态机、取消/退款；
- 商家接单/拒单/出餐、菜品库存；
- 配送员抢单/取餐/送达/异常；
- 售后申请/仲裁、店铺审核、用户管理、统计、操作日志；
- 59 个单元测试。

运行：

```powershell
cd lab3
python main.py
```

测试：

```powershell
python -m unittest discover -s tests -v
```

详细说明见 [lab3/README.md](lab3/README.md)。
