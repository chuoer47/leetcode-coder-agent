# 核心接口文档总览

本目录对应 `src/leetcode_multi_agent/` 核心业务包的接口协议。

## 本目录文档

- `versioning.md`：协议版本策略（`v1` 冻结基线，新增协议按 `v2`）
- `agent_protocol.md`：各 Agent 输入/输出协议
- `reviewer_test_loop.md`：Reviewer/TestAgent 闭环状态机
- `scoring_contract.md`：规则评分、ScoreAgent、融合协议
- `storage_schema.md`：SQLite 存储结构与字段定义
- `logging_contract.md`：编排层事件语义（日志基础设施见 `docs/activity_log/`）
- `leetcode_sync_contract.md`：LeetCode 拉题与归一化缓存协议（核心实现：`src/leetcode_core/sync.py`）
- `leetcode_submit_contract.md`：LeetCode 半自动提交协议（核心实现：`src/leetcode_core/submit.py`）

## 跨目录协议

- 执行层协议：`docs/execution/`
- WebUI 协议：`docs/leetcode_ma_webui/webui_contract.md`
- 日志基础设施协议：`docs/activity_log/logging_contract.md`

## 约束

1. 所有协议对象必须包含 `schema_version`。
2. `v1` 字段已冻结；`v2` 允许向后兼容追加字段。

协议解析错误类型（实现层）：

- `ProtocolValidationError`：字段缺失/类型不匹配
- `ProtocolVersionError`：`schema_version` 不支持
- `ProtocolSemanticError`：字段值合法但语义非法
