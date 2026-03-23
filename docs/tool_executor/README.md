# Tool Executor 项目文档

`tool_executor` 是所有 Agent 工具调用的统一入口。

## 1. 目标

- 用配置驱动注册工具。
- 用统一协议描述工具调用结果。
- 对系统操作类工具统一处理审批、沙盒、重试和降级。

## 2. 目录结构

- `src/tool_executor/model/`
  - 工具调用协议模型（`v2`）。
- `src/tool_executor/registry.py`
  - 工具注册与查找。
- `src/tool_executor/router.py`
  - 工具名解析与路由。
- `src/tool_executor/executor.py`
  - 执行编排层。
- `src/tool_executor/loader.py`
  - 从 `tools.v2.json` 加载工具。
- `src/tool_executor/adapters.py`
  - 对现有项目工具的适配层。
- `src/tool_executor/service.py`
  - 面向业务层的轻量服务封装。

## 3. 当前已接入工具

- 题目与执行：
  - `load_problem`
  - `run_solution_tests`
  - `run_test_generator`
  - `generate_duel_cases`
  - `generate_duel_dataset`
  - `run_duel`
- Workspace（run scoped）：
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
- 记忆与数据：
  - `retrieve_memories`
  - `list_runs`
  - `score_trend`
- LeetCode：
  - `fetch_leetcode_problem`
  - `prepare_submission`
  - `submit_solution`
  - `check_submission_status`
- Shell：
  - `shell_list_directory`
  - `shell_read_file`
  - `shell_search_text`
  - `shell_write_file`
  - `shell_environment_info`
- 模板：
  - `template_retrieve`

## 4. 当前接入范围

- `leetcode_multi_agent`
  - 编排层与 CLI 统一走 `ToolExecutionService`。
- `mini_codex4lc`
  - ReAct loop 中的工具调用统一走 `ToolExecutionService`。
  - 主 Agent 仅调用 `template_retrieve`，不直接暴露模板 shell 工具。
  - `template_retrieve` 在 `tool_executor` 内部通过受限只读 shell 工具探索 `templates/`。
  - 旧的独立模板工具兼容链路已移除，不再保留双套工具名。
- `leetcode_ma_webui` / `mini_codex4lc_webui`
  - Web 侧的拉题、提交、查询链路统一走 `ToolExecutionService`。

## 5. 文档入口

- 协议细节：`docs/tool_executor/tool_executor_contract.md`
- 模板库契约：`docs/tool_executor/template_library_contract.md`
- 相关安全边界：
  - `docs/execution/shell_tools_contract.md`
  - `docs/execution/duel_tools_contract.md`
