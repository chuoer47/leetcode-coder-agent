# mini_codex4lc 运行契约（v2）

## 1. 入口

```bash
leetcode-ma-mini run --problem <problem_json_path> [--backend openai] [--model <id>] [--env-file <path>]
```

在线提交入口：

```bash
leetcode-ma-mini run-online --problem <problem_json_path> [--backend openai] [--model <id>] [--env-file <path>]
```

`problem` 结构沿用统一题目 JSON，不要求一定来自 `examples/problems/`。

## 2. 状态机流程

固定六态：

1. `analyze`
2. `implement`
3. `base_test`
4. `duel_generate`
5. `duel_validate`
6. `finalize`

## 3. 状态迁移约束

- 每个状态的下一步只允许从 `transition_options` 中选择。
- 不是模型自由跳图，而是运行时限定候选迁移分支。
- 模型可以选择“继续留在当前状态再做一次动作”或“结束当前状态”。

## 4. 状态动作协议

`action_type` 只允许：

- `tool_call`
- `state_done`
- `final_answer`

约束：

- `state_done` 必须给 `state_summary`。
- 若要迁移状态，`next_state` 必须属于当前状态的允许迁移集合。
- `final_answer` 只允许在 `finalize` 状态。

## 5. 状态级工具约束

- `analyze`
  - 可用：`retrieve_memories`
- `implement`
  - 可用：`template_retrieve`
- `base_test`
  - 可用：`run_solution_tests`
- `duel_generate`
  - 可用：`generate_duel_dataset`
- `duel_validate`
  - 可用：`run_duel`
- `finalize`
  - 不调工具，输出最终代码和总结

## 6. 关键运行守卫

- `implement -> state_done`
  - 必须带 `candidate_code`。
  - 需要模板时通过 `template_retrieve(query)` 获取模板代码；若返回空，继续实现，不做模板兜底探索。
- `base_test -> state_done`
  - 必须先对当前候选代码执行过 `run_solution_tests`。
- `finalize -> final_answer`
  - 必须带 `final_code`，否则回退到当前候选代码或占位实现。
- 轮次上限守卫
  - 若 `implement` / `base_test` / `duel_generate` / `duel_validate` 尚未形成该状态的最小产物，达到 `state_max_turns` 时不会被强制迁移，而是留在原状态继续。

## 7. 对拍约束

- `duel_generate` 会生成并落盘 `duel_dataset.json`。
- 数据集同时包含：
  - 基础样例
  - 轻量变异样例
  - 小范围样例
  - 极端样例
- `duel_validate` 只使用失败摘要进入后续判断，不把整份大数据集直接塞给模型。

## 8. 协议容错

- `action_type` 缺失时，运行时会根据 `tool_name / final_code / state_summary` 做轻量推断。
- 若模型返回了不可解析 JSON（例如截断字符串），会按 `protocol_error` 记一次错误并继续当前状态重试，而不是直接终止整次运行。
- 非法 `next_state` 会被运行时拒绝，并保留在当前状态或走默认兜底。
- 若整次运行最终没有可用代码，会写入占位实现，避免流程直接崩溃。

## 9. 关键环境变量

- `MC4LC_MAX_STEPS`
- `MC4LC_MAX_TOOL_ERRORS`
- `MC4LC_STATE_MAX_TURNS`
- `MC4LC_ENABLE_DUEL`
- `MC4LC_MAX_BASE_REPAIR_ROUNDS`
- `MC4LC_MAX_DUEL_REPAIR_ROUNDS`
- `MC4LC_DUEL_TOP_K`
- `MC4LC_DUEL_MAX_CASES`
- `MC4LC_API_TIMEOUT_SECONDS`
- `MC4LC_API_MAX_RETRIES`
