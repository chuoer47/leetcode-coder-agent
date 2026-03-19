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
- 模板探索：
  - `template_list_directory`
  - `template_read_file`
  - `template_search_text`

## 4. 当前接入范围

- `leetcode_multi_agent`
  - 编排层与 CLI 统一走 `ToolExecutionService`。
- `mini_codex4lc`
  - 状态机中的工具调用统一走 `ToolExecutionService`。
  - `implement` 当前使用受限 `shell_*` 探索 `templates/`，而不是直接暴露任意工作区读权限。
- `leetcode_ma_webui` / `mini_codex4lc_webui`
  - Web 侧的拉题、提交、查询链路统一走 `ToolExecutionService`。

## 5. 文档入口

- 协议细节：`docs/tool_executor/tool_executor_contract.md`
- 相关安全边界：
  - `docs/execution/shell_tools_contract.md`
  - `docs/execution/template_tools_contract.md`
  - `docs/execution/duel_tools_contract.md`
