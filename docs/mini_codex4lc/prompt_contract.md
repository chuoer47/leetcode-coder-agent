# mini_codex4lc Prompt 契约（v2）

## 1. 配置文件

默认配置：`src/mini_codex4lc/prompts/config.json`

```json
{
  "schema_version": "v2",
  "default_profile": "default",
  "profiles": {
    "default": {
      "planner_system": "templates/planner_system.md",
      "react_system": "templates/react_system.md"
    }
  }
}
```

## 2. Planner 输出 JSON

必填：

- `schema_version`
- `objective`
- `done_definition`
- `steps[]`

`steps[]` 每项必填：

- `step_id`
- `goal`
- `exit_condition`

## 3. ReAct 输出 JSON

公共必填：

- `schema_version`
- `action_type`
- `thought`

当 `action_type=tool_call`：

- 必填：`tool_name`、`tool_arguments`
- 可选：`candidate_code`、`approach`、`time_complexity`、`space_complexity`

当 `action_type=final_answer`：

- 必填：`final_code`
- 建议：`approach`、`time_complexity`、`space_complexity`

## 4. 协议错误处理

- 缺字段或字段类型错误：`ProtocolParseError`
- 不支持的 `schema_version`：`ProtocolParseError`
- `final_answer` 缺 `final_code`：若存在 `candidate_code` 则回退，否则抛错
