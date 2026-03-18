# mini_codex4lc Prompt 契约（v2）

## 1. 配置文件

默认配置：`src/mini_codex4lc/prompts/config.json`

```json
{
  "schema_version": "v2",
  "default_profile": "default",
  "profiles": {
    "default": {
      "state_react_system": "templates/state_react_system.md"
    }
  }
}
```

## 2. System Prompt 键

- `state_react_system`

## 3. User Prompt 结构

由 `build_state_react_user_prompt(...)` 生成，核心字段：

- `schema_version`
- `task=state_react_step`
- `state`（`name/goal/exit_criteria/allowed_tools`）
- `policy`（包含 `state_max_turns`、`duel_top_k` 等）
- `problem`
- `retrieved_memories`
- `state_metrics`
- `working_state`
- `trace_tail`

## 4. 模型输出 JSON

公共必填：

- `schema_version`
- `action_type`：`tool_call` / `state_done` / `final_answer`
- `thought`

可选：

- `candidate_code`
- `oracle_code`
- `approach`
- `time_complexity`
- `space_complexity`

当 `action_type=tool_call`：

- 必填：`tool_name`、`tool_arguments`

当 `action_type=state_done`：

- 必填：`state_summary`

当 `action_type=final_answer`：

- 必填：`final_code`

## 5. 协议错误处理

- 缺字段/类型错误：`ProtocolParseError`
- 不支持版本：`ProtocolParseError`
- `final_answer` 缺 `final_code`：
  - 若 `candidate_code` 存在则回退
  - 否则抛错
