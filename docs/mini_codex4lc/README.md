# mini_codex4lc（v2）

`mini_codex4lc` 是仓库内的独立单 Agent 项目，当前采用：

- 单 ReAct loop（无硬编码状态机）
- Tool Executor 工具路由与执行
- 本地执行（可选沙盒）+ 可选对拍
- 可选记忆检索（RAG）

目标是复刻一条最小但可扩展的 “LLM <-> 工具 <-> 观测 <-> LLM” 闭环链路，便于后续接入更复杂的记忆系统、回归基准集、评测体系等。

## 1. 单 ReAct Loop 是什么

运行时会反复执行下面的循环，直到任务完成或预算耗尽：

1. 构建 system prompt + user prompt（包含题目、预算、工具列表、近期轨迹、working_state 等）。
2. 调用模型，模型只能输出一个 JSON：
   - `tool_call`：调用某个工具获取观测（例如跑测试/对拍/检索模板）。
   - `final_answer`：输出最终代码并请求结束。
3. 若是 `tool_call`：
   - 运行时执行工具（通过 Tool Executor）。
   - 把工具结果摘要写入轨迹并追加到下一轮上下文。
4. 若是 `final_answer`：
   - 运行时会做“最薄完成性判断”：对 `final_code` 跑一次本地样例。
   - 若本地样例未通过，会把失败摘要回灌给模型继续修复（直到预算耗尽）。

## 2. 当前工具白名单（主 Agent）

主 Agent 只允许调用以下工具（其余工具即使存在，也会被运行时拒绝）：

- `template_retrieve`
- `run_solution_tests`
- `generate_duel_cases`（可选）
- `generate_duel_dataset`（推荐用它）
- `run_duel`
- `retrieve_memories`（通常由运行时预先注入，也可按需重检索）

## 3. 模板检索子代理（`template_retrieve`）

为降低“主 Agent 直接 shell 探索模板库”的上下文浪费，模板探索被解耦为子代理：

- 主 Agent 只调用 `template_retrieve(query)`。
- 子代理在 `tool_executor` 内部运行，且仅可调用只读 shell 工具探索 `templates/`。
- 子代理输出固定为：
  - `templates`: 模板代码字符串数组（完整代码，不裁剪）
  - `message`: 模板类型简述
- 子代理报错或未找到：返回空结果 `{"templates":[],"message":""}`，主 Agent 继续解题，不做兜底模板探索。

## 4. 输出产物

输出目录：`outputs/mini_codex4lc/<slug>/<run_id>/`

主要文件：

- `solution.py`
- `react_trace.jsonl`
- `react_trace.json`
- `run_summary.json`
- `logs/run.jsonl`
- `duel/duel_dataset.json`（当调用过 `generate_duel_dataset` 时存在）

说明：

- 历史版本的 `state_machine.json` 已移除。

## 5. Debug 能力

`--debug` 会：

- 把日志级别切到 `DEBUG`
- 在控制台打印并落盘模型输入/输出预览（便于回溯 prompt 与 model_output）

## 6. 在线提交命令

`run-online` 会自动完成：

1. 本地运行单题（单 ReAct loop）。
2. 从输出目录构建提交载荷。
3. 自动提交到 `leetcode.cn` 并轮询状态，写入 `online_submission.json`。

示例：

```bash
leetcode-ma-mini run-online \
  --env-file .env.mini_codex4lc \
  --problem examples/problems/two_sum.json \
  --backend openai
```

## 7. 相关文档

- 运行契约：`docs/mini_codex4lc/runtime_contract.md`
- Prompt 契约：`docs/mini_codex4lc/prompt_contract.md`
- 环境变量：`docs/mini_codex4lc/ENV.md`
- Web 页面：`docs/mini_codex4lc_webui/`
- 工具系统：`docs/tool_executor/`

