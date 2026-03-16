# 协议版本策略

## 当前版本

- 冻结版本：`v1`
- 生效日期：2026-03-11

## 兼容规则

1. `v1` 已冻结，不允许删除或重命名字段。
2. 允许新增可选字段（必须提供默认行为）。
3. 若出现不兼容变更，必须升级到 `v2`。

## 最低必填字段

所有结构化协议对象必须包含：

- `schema_version`

## 典型对象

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
