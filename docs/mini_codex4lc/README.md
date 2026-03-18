# mini_codex4lc（v2）

`mini_codex4lc` 已从 `Planner + ReAct` 改造为 **硬编码 6 状态机 + 状态内 ReAct + Tool Executor**。

## 1. 状态机

固定顺序：

1. `analyze`
2. `implement`
3. `base_test`
4. `duel_generate`
5. `duel_validate`
6. `finalize`

默认开启对拍（`generate_duel_cases + run_duel`）。

## 2. 目录结构

- `src/mini_codex4lc/runner.py`：状态机编排与容错
- `src/mini_codex4lc/state_machine.py`：状态定义与工具白名单
- `src/mini_codex4lc/react_agent.py`：状态感知 ReAct 决策
- `src/mini_codex4lc/protocol.py`：状态动作协议解析
- `src/mini_codex4lc/gateway.py`：ToolExecutionService 网关
- `src/mini_codex4lc/prompts/`：提示词配置与模板
- `src/mini_codex4lc/model/`：运行模型
- `src/mini_codex4lc/cli.py`：命令行入口

## 3. 当前工具白名单

- `retrieve_memories`（analyze）
- `run_solution_tests`（base_test）
- `generate_duel_cases`（duel_generate）
- `run_duel`（duel_validate）

## 4. 运行命令

```bash
leetcode-ma-mini run --problem examples/problems/two_sum.json --backend openai
```

推荐专用环境文件：

```bash
cp .env.mini_codex4lc.example .env.mini_codex4lc
leetcode-ma-mini run --env-file .env.mini_codex4lc --problem examples/problems/two_sum.json --backend openai
```

## 5. 输出产物

输出目录：`outputs/mini_codex4lc/<slug>/<run_id>/`

- `solution.py`：最终代码
- `state_machine.json`：状态迁移历史与修复计数
- `react_trace.jsonl`：逐轮轨迹
- `react_trace.json`：轨迹数组
- `run_summary.json`：汇总（`schema_version=v2`）
- `logs/run.jsonl`：运行日志（开启 JSONL 时）

## 6. Debug 回溯

`--debug` 会：

- 开启 `DEBUG` 级别
- 强制 `prompt/code` 记录模式为 `preview`
- 在 LLM 元数据中标记 `debug_tag=mini_codex4lc.debug.state-react`
- 控制台打印模型输入/输出预览（可回溯）

## 7. 约束

- 不使用 stub；LLM/API 异常直接抛错。
- `final_answer` 仅允许在 `finalize` 状态结束时产出。
- 对拍失败按修复轮次回退到 `implement`，超过预算后收敛到 `finalize`。
- `implement -> state_done` 必须携带 `candidate_code`，否则记为错误并留在当前状态。
- `base_test -> state_done` 必须先对当前 `candidate_code` 调用一次 `run_solution_tests`。
- 若多轮后仍无可用代码，运行时会写入占位实现并给出 `fallback_placeholder_code`，避免流程崩溃。

## 8. Ollama（qwen3）默认优化

走本地 `Ollama + qwen3*` 时，LLM 层默认启用：

- `extra_body={"think": false}`（减少思维链输出）
- `max_tokens=1200`（限制单次响应上限，降低超时概率）
