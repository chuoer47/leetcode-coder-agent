# mini_codex4lc 运行契约（v2）

## 1. 入口

```bash
leetcode-ma-mini run --problem <problem_json_path> [--backend openai] [--model <id>] [--env-file <path>]
```

`problem` 结构沿用 `leetcode_multi_agent.model.Problem`。

## 2. 状态机流程

固定 6 状态：

1. `analyze`
2. `implement`
3. `base_test`
4. `duel_generate`
5. `duel_validate`
6. `finalize`

说明：

- 状态迁移由运行时硬编码控制，不由模型自由规划。
- ReAct 只负责状态内动作（调工具、完成状态、最终回答）。
- 默认启用对拍；可通过 `MC4LC_ENABLE_DUEL=0` 关闭。

## 3. 状态内动作协议

`ActionDecision.action_type`：

- `tool_call`
- `state_done`
- `final_answer`

`final_answer` 仅允许在 `finalize` 状态使用。

## 4. 工具约束

按状态限定：

- `analyze`: `retrieve_memories`
- `implement`: `run_solution_tests`
- `base_test`: `run_solution_tests`
- `duel_generate`: `generate_duel_cases`
- `duel_validate`: `run_duel`
- `finalize`: 无

## 5. 容错策略

1. 状态内轮次上限：`state_max_turns`
2. 触发上限后自动补齐关键工具（A->B 强制迁移）
3. `base_test` 失败：回退 `implement` 修复，直到 `max_base_repair_rounds`
4. `duel_validate` 失败：回退 `implement` 修复，直到 `max_duel_repair_rounds`
5. 修复预算耗尽：进入 `finalize` 收敛输出

## 6. 关键环境变量

- `MC4LC_MAX_STEPS`
- `MC4LC_MAX_TOOL_ERRORS`
- `MC4LC_STATE_MAX_TURNS`
- `MC4LC_ENABLE_DUEL`
- `MC4LC_MAX_BASE_REPAIR_ROUNDS`
- `MC4LC_MAX_DUEL_REPAIR_ROUNDS`
- `MC4LC_DUEL_TOP_K`
- `MC4LC_DUEL_MAX_CASES`

## 7. 产物与停止原因

产物：

- `solution.py`
- `state_machine.json`
- `react_trace.jsonl`
- `react_trace.json`
- `run_summary.json`

常见 `stopped_reason`：

- `final_answer`
- `fallback_candidate_code`
- `max_steps_reached`
- `max_tool_errors_exceeded`
- `base_repair_budget_exhausted`
- `duel_repair_budget_exhausted`
- `finalize_state_done`
