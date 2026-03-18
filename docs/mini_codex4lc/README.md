# mini_codex4lc（v2）

`mini_codex4lc` 是一个单 Agent MVP，目标是用最小闭环验证 `Planner + ReAct + Tool Executor` 架构。

## 1. 目标与边界

目标：

- 用单 Agent 跑通 LeetCode 题目求解闭环。
- 保留工具调用能力（通过 `tool_executor` 统一路由）。
- 为后续扩容（RAG 重排、回归基准集、更多工具）预留接口。

当前边界：

- 默认仅开放两类工具：
  - `run_solution_tests`
  - `retrieve_memories`
- 不做多 Agent 投票，不做提交工具调用。
- LLM 调用失败直接抛异常，不提供 stub 降级。

## 2. 目录结构

- `src/mini_codex4lc/runner.py`：主流程（load -> plan -> react loop -> final run -> artifacts）
- `src/mini_codex4lc/planner_agent.py`：规划阶段 Agent
- `src/mini_codex4lc/react_agent.py`：ReAct 决策 Agent
- `src/mini_codex4lc/gateway.py`：ToolExecutionService 网关封装
- `src/mini_codex4lc/protocol.py`：Planner/ReAct 协议解析
- `src/mini_codex4lc/prompts/`：提示词配置与模板
- `src/mini_codex4lc/model/`：数据模型（dataclass）
- `src/mini_codex4lc/cli.py`：命令行入口

## 3. 运行命令

安装后可直接执行：

```bash
leetcode-ma-mini run --problem examples/problems/two_sum.json --backend openai
```

推荐使用 mini 专用环境文件：

```bash
cp .env.mini_codex4lc.example .env.mini_codex4lc
leetcode-ma-mini run --env-file .env.mini_codex4lc --problem examples/problems/two_sum.json --backend openai
```

常用参数：

- `--env-file`
- `--max-steps`
- `--max-tool-errors`
- `--observation-window`
- `--observation-preview-chars`
- `--memory-top-k`
- `--disable-memory`
- `--debug`

`--debug` 语义（用于回溯 LLM 行为）：

- 强制开启 `DEBUG` 日志级别。
- mini_codex4lc 运行时会把 `log_prompt_mode/log_code_mode` 切到 `preview`。
- `llm.request/llm.response` 事件会携带 `debug_tag`（`mini_codex4lc.debug.*`），便于检索与过滤。
- 控制台会直接打印 `prompt_system/prompt_user/model_output` 的预览内容（同时写入 `logs/run.jsonl`）。

环境变量命名空间：

- 推荐使用 `MC4LC_*`（独立配置）
- 兼容读取旧变量：`LMA_MINI_CODEX4LC_*` 与 `LLM_*`

## 4. 输出产物

输出目录：`outputs/mini_codex4lc/<slug>/<run_id>/`

核心产物：

- `solution.py`：最终代码
- `plan.json`：Planner 输出
- `react_trace.jsonl`：ReAct 每轮轨迹（行级 JSON）
- `react_trace.json`：完整轨迹数组
- `run_summary.json`：整体摘要（`schema_version=v2`）
- `logs/run.jsonl`：包含 `llm.request/llm.response` 输入输出快照（`--debug` 时可用于回溯）

## 5. 扩容点（后续阶段）

- 工具扩展：在 `runner.py` 放宽 `_ALLOWED_TOOL_NAMES` 并补协议约束。
- 记忆增强：在 `retrieve_memories` 前后增加重排器（reranker）。
- 自动评测：新增基准集回归器，将回归结果写入 `run_summary.json`。
- Prompt 演化：通过 `MC4LC_PROMPT_CONFIG_PATH` 切换模板。

## 6. 相关文档

- `docs/mini_codex4lc/runtime_contract.md`
- `docs/mini_codex4lc/prompt_contract.md`
- `docs/mini_codex4lc/ENV.md`
