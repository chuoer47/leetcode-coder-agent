# mini_codex4lc 运行契约（v2）

## 1. 入口

```bash
leetcode-ma-mini run --problem <problem_json_path> [--backend openai] [--model <id>] [--env-file <path>]
```

`problem` 结构沿用 `leetcode_multi_agent.model.Problem`。

## 2. 状态机流程

固定六态：

1. `analyze`
2. `implement`
3. `base_test`
4. `duel_generate`
5. `duel_validate`
6. `finalize`

约束：

- 状态图由运行时硬编码，模型不能自由跳转。
- 模型在当前状态内只做动作决策。
- 默认启用对拍（可 `MC4LC_ENABLE_DUEL=0` 关闭）。

## 3. 状态动作协议

`ActionDecision.action_type`：

- `tool_call`
- `state_done`
- `final_answer`

`state_done` 必须带 `next_state`，运行时校验是否在 `transition_options` 内。

`final_answer` 仅允许在 `finalize` 状态，其他状态返回错误并继续流程。

额外约束：

- `implement` 状态：`state_done` 必须携带 `candidate_code`。
- `base_test` 状态：若当前代码尚未执行 `run_solution_tests`，禁止 `state_done` 迁移。

## 4. 迁移控制

1. 每个状态有有限 `transition_options`
2. 模型在 `state_done` 中给出 `next_state`
3. 若 `next_state` 非法，运行时回退到默认迁移（并记录 fallback）
4. 达到 `state_max_turns` 时，运行时触发强制迁移兜底

## 5. 工具约束

按状态限定：

- `analyze`: `retrieve_memories`
- `implement`: 无（只产出代码/总结）
- `base_test`: `run_solution_tests`
- `duel_generate`: `generate_duel_cases`
- `duel_validate`: `run_duel`
- `finalize`: 无

## 6. 修复预算

- 基础测试回修预算：`max_base_repair_rounds`
- 对拍回修预算：`max_duel_repair_rounds`

预算耗尽后，`transition_options` 会自动移除回修分支，仅保留收敛分支。

## 7. 协议容错与兜底

- 协议解析支持轻量动作推断：
  - `action_type` 写成状态名（如 `implement`）会归一为 `state_done`。
  - `action_type` 缺失但带 `tool_name/final_code` 时自动推断。
- 若最终未拿到 `final_code` 且无可回退 `candidate_code`：
  - 运行时写入占位实现（`NotImplementedError`）
  - `stopped_reason=fallback_placeholder_code`
  - 避免整次 run 因无代码直接异常退出

## 8. 关键环境变量

- `MC4LC_MAX_STEPS`
- `MC4LC_MAX_TOOL_ERRORS`
- `MC4LC_STATE_MAX_TURNS`
- `MC4LC_ENABLE_DUEL`
- `MC4LC_MAX_BASE_REPAIR_ROUNDS`
- `MC4LC_MAX_DUEL_REPAIR_ROUNDS`
- `MC4LC_DUEL_TOP_K`
- `MC4LC_DUEL_MAX_CASES`

LLM/Ollama 相关：

- `MC4LC_API_TIMEOUT_SECONDS`
- `MC4LC_API_MAX_RETRIES`

## 9. 产物

- `solution.py`
- `state_machine.json`
- `react_trace.jsonl`
- `react_trace.json`
- `run_summary.json`

`state_machine.json` 记录：

- 固定状态序列
- 各状态默认配置
- 实际迁移历史
- 修复计数器
