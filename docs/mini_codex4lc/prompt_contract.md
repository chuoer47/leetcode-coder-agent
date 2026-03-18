# mini_codex4lc Prompt 契约（v2）

## 1. 配置文件

默认配置：`src/mini_codex4lc/prompts/config.json`

```json
{
  "schema_version": "v2",
  "default_profile": "default",
  "profiles": {
    "default": {
      "state_analyze_system": "templates/state_analyze_system.md",
      "state_implement_system": "templates/state_implement_system.md",
      "state_base_test_system": "templates/state_base_test_system.md",
      "state_duel_generate_system": "templates/state_duel_generate_system.md",
      "state_duel_validate_system": "templates/state_duel_validate_system.md",
      "state_finalize_system": "templates/state_finalize_system.md"
    }
  }
}
```

## 2. 状态级 Prompt

每个状态单独系统提示词：

- `state_analyze_system`
- `state_implement_system`
- `state_base_test_system`
- `state_duel_generate_system`
- `state_duel_validate_system`
- `state_finalize_system`

## 3. User Prompt 结构

由 `build_state_react_user_prompt(...)` 生成，核心字段：

- `schema_version`
- `task=state_react_step`
- `state`（`name/goal/exit_criteria/allowed_tools/transition_options`）
- `policy`
- `problem`
- `retrieved_memories`
- `state_metrics`
- `working_state`
- `trace_tail`

## 4. 模型输出协议

公共必填：

- `schema_version`
- `action_type`：`tool_call` / `state_done` / `final_answer`
- `thought`

当 `action_type=tool_call`：

- 必填：`tool_name`、`tool_arguments`

当 `action_type=state_done`：

- 必填：`state_summary`
- 必填：`next_state`（必须来自 `state.transition_options`）

当 `action_type=final_answer`：

- 必填：`final_code`
- 仅 `finalize` 状态允许

可选增强字段：

- `candidate_code`
- `oracle_code`
- `approach`
- `time_complexity`
- `space_complexity`

## 5. 错误处理

- 字段缺失/类型错误：`ProtocolParseError`（若无法推断动作）
- 不支持 `schema_version`：`ProtocolParseError`
- `final_answer` 缺 `final_code`：
  - 有 `candidate_code` 时回退
  - 否则抛错

协议容错：

- `action_type` 写成状态名（`analyze/implement/...`）时，自动归一为 `state_done`。
- `action_type` 缺失时：
  - 存在 `tool_name` -> 推断为 `tool_call`
  - 存在 `final_code` -> 推断为 `final_answer`
  - 存在 `state_summary/next_state/candidate_code/oracle_code` -> 推断为 `state_done`
