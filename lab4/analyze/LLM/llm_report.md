# 大语言模型分析记录

- 模型：DeepSeek（代码理解与安全审查）
- 输入：`app/analysis_targets.py`、`app/services/order_service.py`、`app/ui/main_window.py` 等关键模块
- Prompt：见 `prompt.txt`
- 输出摘要：
  - `app/analysis_targets.py:20`：f-string 拼接 SQL，存在 SQL 注入（CWE-89）。
  - `app/analysis_targets.py:26`：`get_phone(None)` 会触发 None 索引错误（CWE-476）。
  - `app/analysis_targets.py:50`：`pickle.load` 可被不安全数据利用（CWE-502）。
  - `app/analysis_targets.py:55`：`subprocess.run(..., shell=True)` 存在命令注入风险（CWE-78）。
  - `app/analysis_targets.py:14`：硬编码管理员口令（CWE-798）。
  - `app/ui/main_window.py:317`：模型一度报告 f-string 表名 SQL 注入，但 `_count()` 对表名做了白名单校验（`allowed` 集合），属于误报。
- 人工复核：逐条对照代码和调用上下文，确认前 5 条真实存在；第 6 条因为表名只能来自固定白名单，不能构成注入。
- 结论：LLM 对语义和上下文缺陷较敏感，但会把“字符串拼 SQL”直接判为注入，需要人工检查数据流和输入来源。
