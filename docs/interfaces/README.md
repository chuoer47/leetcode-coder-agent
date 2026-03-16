# 接口文档总览

本目录用于定义系统技术接口与协议。

按 `src` 项目分组：

- `src/execution/`
  - `sandbox_contract.md`
  - `runner_contract.md`
  - `execution_service_contract.md`
- `src/leetcode_multi_agent/`
  - `agent_protocol.md`
  - `reviewer_test_loop.md`
  - `scoring_contract.md`
  - `storage_schema.md`
  - `logging_contract.md`
  - `leetcode_sync_contract.md`
  - `leetcode_submit_contract.md`
- `src/leetcode_ma_webui/`
  - `webui_contract.md`

- `versioning.md`：协议版本策略（当前冻结 `v1`）
- `agent_protocol.md`：各 Agent 输入/输出协议
- `reviewer_test_loop.md`：Reviewer/TestAgent 闭环状态机
- `scoring_contract.md`：规则评分、ScoreAgent、融合协议
- `runner_contract.md`：代码执行与测试生成脚本执行协议
- `execution_service_contract.md`：执行服务解耦协议（`ExecutionService`）
- `storage_schema.md`：SQLite 存储结构与字段定义
- `logging_contract.md`：结构化日志事件协议
- `leetcode_sync_contract.md`：leetcode.cn 拉题与归一化缓存协议
- `leetcode_submit_contract.md`：leetcode.cn 半自动提交协议
- `sandbox_contract.md`：代码执行沙盒协议（nsjail/process）
- `webui_contract.md`：Web 前端 API 协议（Flask）

约束：

1. 所有协议对象必须包含 `schema_version`。
2. `v1` 字段已冻结，新增字段仅允许“向后兼容追加”。
