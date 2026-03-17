# 协议版本策略

## 当前状态（2026-03-17）

- `v1`：已冻结，并以 Git Tag `v1.0.0` 作为里程碑基线。
- `v2`：当前开发版本；从本次开始新增协议与文档均按 `v2` 维护。

## 兼容规则

1. `v1` 已冻结，不允许删除或重命名字段。
2. `v2` 允许新增可选字段，但不允许破坏既有必填字段语义。
3. 若出现不兼容变更，必须升级到 `v3`。

## 最低必填字段

所有结构化协议对象必须包含：

- `schema_version`

## 典型对象（v1 基线）

- `run_summary.json`
- `reviewer_test_request`
- `testagent_output`
- `reviewer_decision`
- `score_response`
- `run_log_event`
- `leetcode_normalized_problem`
- `leetcode_submission_payload`
- `leetcode_submission_status`
- `sandbox_exec_result`
- `web_api_response`

## 新增对象（v2）

- `tool_call_request`
- `tool_call_result`
- `tool_error`
- `tool_definition`
- `tools_config_v2`
