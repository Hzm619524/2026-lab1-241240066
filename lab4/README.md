# 实验四：软件分析、测试与修复

本目录是实验四的完整工作区：

```text
lab4/
├── project/      # 从 lab3 复制的项目代码（含植入缺陷，已修复）
├── analyze/
│   ├── Pylint/         # 静态分析结果
│   ├── LLM/            # 大语言模型分析结果
│   └── FormalChecker/  # 订单状态机有限状态模型检查
├── test/         # 集成测试记录、模糊测试、覆盖率、CI 配置副本
└── .github/workflows/ci.yml（实际文件在仓库根目录）
```

## 分析工具

- Pylint 4.3.0-dev0：从源码方式运行，配置见 `analyze/Pylint/pylint_output.txt`。
- 大语言模型：DeepSeek，prompt 与记录见 `analyze/LLM/`。
- FormalChecker：`analyze/FormalChecker/check_order_state.py`，对 9 个订单状态做有限状态模型检查。

## 测试

```powershell
cd lab4/project
python -m unittest discover -s tests -v
```

当前 74 个测试通过。集成测试见 `project/tests/test_integration.py`，修复回归测试见
`project/tests/test_analysis_fixes.py`。

模糊测试脚本：

```powershell
cd lab4
python test/fuzz_runner.py
```

认证子功能覆盖率（stdlib trace）：

```powershell
python test/coverage_runner.py
```

CI 配置见仓库根目录 `.github/workflows/ci.yml`，副本见 `test/ci.yml`。
