# activity_log 文档

本目录对应 `src/activity_log/`，提供可复用的日志基础设施。

## 能力

1. 控制台 + 轮转文件日志。
2. 运行级 JSONL 日志。
3. 轻量化 SQLite 事件日志存储。
4. 结构化事件模型（`schema_version=v1`）。

## 适用范围

- `leetcode_multi_agent` 编排与 LLM 事件日志
- `execution` 执行活动日志
- `leetcode_core` 拉题/提交链路日志

## 测试映射

- `tests/activity_log/test_logger.py`
