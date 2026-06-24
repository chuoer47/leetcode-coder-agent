# 多 Agent 协议文档总览

本目录只保留 `src/multi_agent/` 直接负责的协议。

## 1. 目录内容

- `versioning.md`
  - 协议版本策略。
- `agent_protocol.md`
  - 各 Agent 输入输出约定。
- `reviewer_test_loop.md`
  - Reviewer / TestAgent 闭环行为。
- `scoring_contract.md`
  - 规则评分、评分 Agent、融合策略。
- `storage_schema.md`
  - SQLite 业务表结构。
- `logging_contract.md`
  - 多 Agent 编排层事件语义。

## 2. 跨项目协议入口

- LeetCode 拉题 / 竞赛 / 提交：[../../../core/docs/api_contract.md](../../../core/docs/api_contract.md)
- 执行层：[../../../execution/README.md](../../../execution/README.md)
- Web：[../../../webui/docs/webui_contract.md](../../../webui/docs/webui_contract.md)
- 日志基础设施：[../../../activity_log/docs/logging_contract.md](../../../activity_log/docs/logging_contract.md)

## 3. 约束

- 所有稳定协议都应带 `schema_version`。
- `v2` 可追加可选字段；删除或重命名字段需要升级大版本。
- 所有 Agent 输出模型均为 Pydantic v2 BaseModel，定义在 `src/multi_agent/model/`。
- 协议解析使用 `model_validate()`，提示词通过 `{schema}` 注入 JSON Schema。
