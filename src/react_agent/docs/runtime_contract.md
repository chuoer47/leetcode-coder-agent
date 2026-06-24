# react_agent 运行契约（v2）

本文档描述 `react_agent` 的运行时行为边界。当前版本为“单 ReAct loop”，不包含硬编码状态机。

## 1. CLI 入口

本地运行单题：

```bash
react-agent run --problem <problem_json_path> [--backend openai] [--model <id>] [--env-file <path>]
```

在线提交（自动提交 + 轮询状态）：

```bash
react-agent run-online --problem <problem_json_path> [--backend openai] [--model <id>] [--env-file <path>]
```

说明：

- `run` 与 `run-online` 共享同一运行器主链路（`ReactAgentRunner`）。
- `run-online` 只在完成判定上增加“在线已通过”约束。

## 2. 单 ReAct Loop 行为

运行时按以下循环执行，直到完成或预算耗尽：

1. 构建 system/user prompt（题目、工具目录、working_state、轨迹、预算）。
2. 调用模型，模型输出仅两类：
   - `tool_call`
   - `final_answer`
3. `tool_call`：
   - 通过 Tool Executor 执行工具。
   - 结果摘要写入 `react_trace` 并回灌下一轮上下文。
4. `final_answer`：
   - 若有 `final_code`，运行时会落盘到 `workspace/solution.py`。
   - 运行时总会执行一次 `workspace_run_solution_tests` 作为最薄完成性校验。
   - 若未通过，则写入失败摘要并继续循环修复。
   - 若当前是 `run-online`，还要求最近一次在线提交 `accepted=true`，否则拒绝结束并继续循环。

## 3. 预算与停止原因

核心预算：

- `max_steps`
- `max_tool_errors`
- `observation_window`

常见停止原因：

- `final_answer`
- `max_steps_reached`
- `max_tool_errors_exceeded`
- `fallback_workspace_solution`
- `fallback_placeholder_code`

## 4. 工具白名单（主 Agent）

白名单来源：`src/react_agent/tools/resources/tool_allowlist.v2.json`（可通过环境变量切换 profile/path）。

默认 profile 允许以下工具：

- `template_retrieve`
- `workspace_write_solution`
- `workspace_write_oracle`
- `workspace_write_gen_cases`
- `workspace_read_solution`
- `workspace_read_oracle`
- `workspace_read_gen_cases`
- `workspace_apply_unified_diff`
- `workspace_run_solution_tests`
- `workspace_leetcode_run`
- `workspace_leetcode_submit`
- `workspace_generate_duel_dataset`
- `workspace_run_duel`
- `retrieve_memories`

说明：

- `workspace_leetcode_run`：本地执行题目样例，返回通过率/失败摘要。
- `workspace_leetcode_submit`：提交当前 `workspace/solution.py` 到 leetcode.cn，并返回在线评测状态。

## 5. 工作态（working_state）

运行时会维护并回灌关键状态：

- `workspace`：是否写入代码、是否生成对拍数据、补丁次数
- `base_run`：最近一次本地运行摘要
- `online_submission`：最近一次在线提交摘要（accepted/status_msg/diagnostics/hint 等）
- `duel_case_summary` / `duel_run`
- `template_retrieval`

其中 `online_submission` 会主动做高价值压缩：

- 保留 `accepted/status_msg/status_runtime/status_memory`
- 保留 `diagnostics.total_correct/total_testcases/correct_ratio`
- 保留少量失败上下文：`last_testcase/expected_output/code_output`
- 补充 `hint`，把评测状态转成下一步动作建议
- 不再把冗长的 `compare_result` 原样回灌给模型，避免噪声污染上下文

`run_summary.json` 会记录 `working_state` 快照与 `online_submission_path`。

此外会记录风险指标 `risk_metrics`，当前包含：

- `protocol_errors`
- `tool_not_allowed`
- `tool_normalize_errors`
- `submission_attempts`
- `sandbox_degrade_events`

## 6. 容错策略

- 协议错误：记一次 `protocol_error`，继续循环。
- 工具错误：记一次 `tool_call(error)`，继续循环。
- `final_answer` 但本地样例失败：记一次 `final_answer_rejected`，继续循环。
- 超过 `max_tool_errors` 或 `max_steps`：按停止原因落盘并退出。

## 7. 子包结构与模块边界

```
src/react_agent/
├── model/          # Pydantic v2 数据模型
├── llm/            # LLM 后端与协议解析
├── tools/          # 工具网关与目录
├── loop/           # 运行循环
│   └── runtime/    # 运行时子模块
├── prompts/        # 提示词模板
└── cli.py          # CLI 入口
```

- `loop/runner.py`
  - 只负责 ReAct 主循环编排与停止条件控制。
- `tools/tool_catalog.py`
  - 负责工具名 canonical 化、allowlist 读取、工具目录去重。
- `loop/runtime/normalize.py`
  - 负责工具参数归一化。
- `loop/runtime/state.py`
  - 负责 working_state 更新。
- `loop/runtime/compact.py`
  - 负责观测摘要压缩，防止上下文膨胀。
- `loop/runtime/io.py`
  - 负责运行产物落盘、workspace 文件读取、gateway runtime context 注入。
- `loop/risk_tracker.py`
  - 负责风险指标计数（协议错误、工具越权、参数归一化异常、提交次数、沙盒降级事件）。
- `llm/protocol.py`
  - 使用 Pydantic `model_validate` 解析 LLM 响应。
