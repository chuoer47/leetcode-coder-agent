# mini_codex4lc 运行契约（v2）

本契约描述 `mini_codex4lc` 的运行时行为边界。当前版本为“单 ReAct loop”，不包含硬编码状态机。

## 1. CLI 入口

本地运行单题：

```bash
leetcode-ma-mini run --problem <problem_json_path> [--backend openai] [--model <id>] [--env-file <path>]
```

在线提交（自动提交 + 轮询状态）：

```bash
leetcode-ma-mini run-online --problem <problem_json_path> [--backend openai] [--model <id>] [--env-file <path>]
```

说明：

- `problem` 沿用统一题目 JSON（不要求一定来自 `examples/problems/`）。

## 2. 单 ReAct Loop 行为

运行时按以下循环执行，直到“完成”或预算耗尽：

1. 构建 system/user prompt（题目、工具列表、working_state、近期轨迹、预算等）。
2. 调用模型，要求输出一个 JSON：
   - `tool_call`：调用工具。
   - `final_answer`：给出最终答案。
3. 若为 `tool_call`：
   - 通过 Tool Executor 执行工具。
   - 把工具输出摘要写入 `react_trace`，并回灌下一轮上下文。
4. 若为 `final_answer`：
   - 运行时会确保 `workspace/solution.py` 存在（优先使用 `final_code` 落盘，或沿用前面写入的文件）。
   - 运行时会对 `workspace/solution.py` 做一次本地样例校验（`workspace_run_solution_tests`）。
   - 若样例未通过：把失败摘要写入轨迹，继续循环让模型修复。

“最薄完成性判断”：

- 当且仅当 `final_code` 通过本地样例时，才认为该轮 `final_answer` 可结束流程。
- 即便本地样例通过，仍可能在 LeetCode 隐藏用例失败；该风险由后续在线提交阶段暴露。

## 3. 预算与停止原因

核心预算：

- `max_steps`：最大 ReAct 轮次（每轮最多一个工具调用或一次最终输出）。
- `max_tool_errors`：允许的工具/协议错误总次数。
- `observation_window`：向模型回灌的近期轨迹条数。

常见停止原因：

- `final_answer`：模型给出 `final_answer`，且本地样例通过。
- `max_steps_reached`：达到最大轮次仍未收敛。
- `max_tool_errors_exceeded`：工具调用/协议错误超过上限。
- `fallback_workspace_solution`：未拿到可结束的 `final_answer`，但 `workspace/solution.py` 已存在，使用该文件作为最终代码。
- `fallback_placeholder_code`：既没有可用 `final_answer`，也没有 `workspace/solution.py`，落盘占位实现以保证流程不中断。

## 4. 模型输出协议（简述）

公共字段：

- `schema_version`: 固定 `"v2"`
- `action_type`: 只允许 `"tool_call"` 或 `"final_answer"`
- `thought`: 必填（简短即可）

### 4.1 `tool_call`

必填：

- `tool_name`
- `tool_arguments`（对象）

### 4.2 `final_answer`

可选：

- `final_code`（Python 代码字符串；顶层函数名必须等于题目 `function_name`）
  - 若省略，表示代码已通过工具写入 `workspace/solution.py`。
  - 运行时会在结束前做本地样例校验。

可选：

- `approach` / `time_complexity` / `space_complexity`

## 5. 工具白名单与语义

主 Agent 允许调用的工具（运行时会拒绝其他工具名）：

- `template_retrieve`：模板检索子代理（入参只有 `query`，出参固定 `templates/message`）。
- `workspace_write_solution`：写入 `workspace/solution.py`。
- `workspace_write_oracle`：写入 `workspace/oracle.py`。
- `workspace_write_gen_cases`：写入 `workspace/gen_cases.py`。
- `workspace_read_solution` / `workspace_read_oracle` / `workspace_read_gen_cases`：读取 workspace 文件片段。
- `workspace_apply_unified_diff`：对 workspace 文件应用 unified diff。
- `workspace_run_solution_tests`：运行 `workspace/solution.py` 的基础样例。
- `workspace_generate_duel_dataset`：生成对拍输入并落盘 `workspace/cases.json`。
- `workspace_run_duel`：运行 `workspace/solution.py` 与 `workspace/oracle.py` 的对拍。
- `retrieve_memories`：按查询文本检索历史记忆（通常由运行时预先注入，也可按需重检索）。

## 6. 容错策略

- 协议错误（例如模型输出不是合法 JSON）：
  - 记为一次 `protocol_error`，计入 `tool_errors`，并继续循环重试。
- 工具错误（执行失败/超时/不允许的工具）：
  - 记为一次 `tool_call` 的 error，计入 `tool_errors`。
- `final_answer` 但本地样例失败：
  - 记为一次 `final_answer_rejected`，计入 `tool_errors`，继续循环让模型修复。
