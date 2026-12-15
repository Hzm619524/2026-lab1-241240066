# 模糊测试记录

- 工具：`fuzz_runner.py`（Python 标准库 `random` 的确定性变异 fuzzer；环境无法安装 Atheris/AFL++，因此采用轻量替代方案）
- 种子：`20261216`
- 配置：5000 次迭代，输入语料包含 `None`、空串、数字、字符串、列表、字典和拼接数字
- 目标：`analysis_targets.get_phone`、`analysis_targets.parse_int`

## 修复前

运行脚本记录到 20 条异常（前 5 条保存在 `fuzz_findings_before_fix.json`），典型输入：

```text
get_phone(None) -> TypeError: 'NoneType' object is not subscriptable
get_phone('')   -> TypeError: string indices must be integers
get_phone(-1)   -> TypeError: 'int' object is not subscriptable
```

其中 `get_phone(None)` 对应 CWE-476，被列为真实缺陷。

## 修复后

`get_phone` 增加 `isinstance(user, dict)` 判断；`parse_int` 只捕获 `TypeError`、`ValueError`。再次运行：

```json
{"seed": 20261216, "iterations": 5000, "findings": 0}
```

结果见 `fuzz_findings_after_fix.json`。
