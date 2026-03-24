# src / docs / tests 映射

本文档用于快速定位每个 `src` 项目对应的文档和测试目录。

## 1. `src/activity_log/`

- 职责：结构化日志、JSONL、SQLite 事件存储。
- 关键代码：`logger.py`
- 对应文档：
  - `docs/activity_log/README.md`
  - `docs/activity_log/logging_contract.md`
- 对应测试：
  - `tests/activity_log/`

## 2. `src/execution/`

- 职责：统一代码执行与沙盒隔离。
- 关键代码：
  - `service.py`
  - `policy.py`
  - `sandbox_runner.py`
  - `code_runner.py`
  - `test_script_runner.py`
  - `duel_case_generator.py`
  - `duel_dataset_builder.py`
  - `duel_runner.py`
  - `shell_tools/`
  - `model/`
- 对应文档：
  - `docs/execution/README.md`
  - `docs/execution/execution_service_contract.md`
  - `docs/execution/runner_contract.md`
  - `docs/execution/sandbox_contract.md`
  - `docs/execution/duel_tools_contract.md`
  - `docs/execution/shell_tools_contract.md`
- 对应测试：
  - `tests/execution/`

## 3. `src/leetcode_core/`

- 职责：LeetCode 业务核心。
- 关键代码：
  - `sync.py`
  - `contest_sync.py`
  - `submit.py`
  - `model/`
- 对应文档：
  - `docs/leetcode_core/README.md`
  - `docs/leetcode_core/api_contract.md`
- 对应测试：
  - `tests/leetcode_core/`

## 4. `src/tool_executor/`

- 职责：工具注册、路由、执行编排。
- 关键代码：
  - `registry.py`
  - `router.py`
  - `executor.py`
  - `loader.py`
  - `adapters.py`
  - `service.py`
  - `config/tools.v2.json`
  - `model/`
- 对应文档：
  - `docs/tool_executor/README.md`
  - `docs/tool_executor/tool_executor_contract.md`
- 对应测试：
  - `tests/tool_executor/`

## 5. `src/leetcode_multi_agent/`

- 职责：多 Agent 主业务。
- 关键代码：
  - `orchestrator.py`
  - `agents/`
  - `scoring.py`
  - `storage.py`
  - `model/`
  - `prompts/`
  - `aop/`
  - `errors/`
  - `cli.py`
- 对应文档：
  - `docs/leetcode_multi_agent/README.md`
  - `docs/leetcode_multi_agent/ARCHITECTURE.md`
  - `docs/leetcode_multi_agent/USAGE.md`
  - `docs/leetcode_multi_agent/ENV.md`
  - `docs/leetcode_multi_agent/PROMPTS.md`
  - `docs/leetcode_multi_agent/interfaces/`
- 对应测试：
  - `tests/leetcode_multi_agent/`
  - `tests/pipeline/`
  - `tests/contracts/`

## 6. `src/leetcode_ma_webui/`

- 职责：门户页和 `leetcode_multi_agent` Web。
- 关键代码：
  - `app.py`
  - `api.py`
  - `services.py`
  - `static/`
- 对应文档：
  - `docs/leetcode_ma_webui/README.md`
  - `docs/leetcode_ma_webui/WEBUI.md`
  - `docs/leetcode_ma_webui/webui_contract.md`
- 对应测试：
  - `tests/webui/`

## 7. `src/mini_codex4lc/`

- 职责：单 Agent ReAct loop（无状态机）+ Tool Executor。
- 关键代码：
  - `runner.py`
  - `tool_catalog.py`
  - `runtime_helpers.py`
  - `runtime_io.py`
  - `risk_tracker.py`
  - `react_loop_agent.py`
  - `gateway.py`
  - `protocol.py`
  - `prompts/`
  - `model/`
  - `cli.py`
- 对应文档：
  - `docs/mini_codex4lc/README.md`
  - `docs/mini_codex4lc/runtime_contract.md`
  - `docs/mini_codex4lc/prompt_contract.md`
  - `docs/mini_codex4lc/ENV.md`
- 对应测试：
  - `tests/mini_codex4lc/`

## 8. `src/mini_codex4lc_webui/`

- 职责：`mini_codex4lc` 的独立 Web 页面与接口。
- 关键代码：
  - `app.py`
  - `api.py`
  - `services.py`
  - `static/`
- 对应文档：
  - `docs/mini_codex4lc_webui/README.md`
  - `docs/mini_codex4lc_webui/webui_contract.md`
- 对应测试：
  - `tests/mini_codex4lc_webui/`

## 9. `src/leetcode_benchmark/`

- 职责：baseline / agent 实验、自动提交、指标汇总、报告生成。
- 关键代码：
  - `config.py`
  - `baseline_runner.py`
  - `submission.py`
  - `metrics.py`
  - `report.py`
  - `suite.py`
  - `cli.py`
  - `model/`
- 对应文档：
  - `docs/leetcode_benchmark/README.md`
  - `docs/leetcode_benchmark/CLI.md`
  - `docs/leetcode_benchmark/METRICS.md`
- 对应测试：
  - `tests/leetcode_benchmark/`
