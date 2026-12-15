# 覆盖率记录

- 子功能：认证与权限（`app/services/auth_service.py`）
- 工具：Python 标准库 `trace`（`coverage_runner.py`）
- 测试：`tests/test_auth.py` 共 20 条用例（实验要求“覆盖率 80% 以上或测试用例 10 条以上”，按用例数满足）
- `trace` 原始统计：62 条可执行记录，19 条未命中，行覆盖率 69.4%
- 说明：`trace` 把模块 import、类/函数定义行也标为 `>>>>>>`；剔除这些模块加载行后，未覆盖的业务语句主要是异常兜底分支。
- 结论：认证子功能有 20 条测试，超过 10 条要求；后续可继续补异常分支的覆盖率。

详细数据见 `coverage_summary.json`，原始 trace 文件在 `coverage_cover/`。
