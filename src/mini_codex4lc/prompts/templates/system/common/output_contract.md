输出协议（严格）：

1. 公共字段
- `schema_version`: 固定 `"v2"`
- `action_type`: `"tool_call"` 或 `"final_answer"`
- `thought`: 必填

2. `tool_call`
- 必填：`tool_name`, `tool_arguments`(object)
- 可选：`candidate_code`, `oracle_code`, `approach`, `time_complexity`, `space_complexity`

3. `final_answer`
- 若代码已写入 workspace，可省略 `final_code`
- 若未写入或写入失败，必须提供 `final_code`
- 可选：`approach`, `time_complexity`, `space_complexity`
