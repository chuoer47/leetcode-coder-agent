# Tool Executor 项目文档

## 1. 项目定位

`tool_executor` 是独立于 `leetcode_multi_agent` 业务编排层的工具执行基础设施。

目标：

- 给 Agent 提供统一的工具调用入口。
- 通过配置驱动实现工具注册与发现。
- 在执行层统一处理审批、沙箱选择、重试与降级。

## 2. 目录结构

- `src/tool_executor/model/`：调用协议模型（`schema_version=v2`）
- `src/tool_executor/registry.py`：工具注册与查找
- `src/tool_executor/router.py`：工具名解析与路由
- `src/tool_executor/executor.py`：执行编排（审批/沙箱/重试/降级）
- `src/tool_executor/loader.py`：从配置加载注册表
- `src/tool_executor/adapters.py`：现有工具适配层
- `src/tool_executor/config/tools.v2.json`：默认配置
- `src/tool_executor/service.py`：面向调用方的轻量服务入口

## 3. 当前接入工具

- `load_problem`
- `run_solution_tests`
- `run_test_generator`
- `generate_duel_cases`
- `run_duel`
- `retrieve_memories`
- `list_runs`
- `score_trend`
- `fetch_leetcode_problem`
- `prepare_submission`
- `submit_solution`（自动提交，无人工确认）
- `check_submission_status`
- `shell_list_directory`
- `shell_read_file`
- `shell_write_file`（需审批）
- `shell_environment_info`

## 3.1 当前接入范围（已切换）

- `leetcode_multi_agent/orchestrator.py`：题目加载、执行、记忆检索、趋势查询统一走 `ToolExecutionService`
- `leetcode_multi_agent/cli.py`：`list-runs`、`score-trend`、`fetch-leetcode` 统一走 `ToolExecutionService`
- `leetcode_ma_webui/services.py`：查询、拉题、提交链路统一走 `ToolExecutionService`

## 4. 最小使用示例

```python
from tool_executor.model import ToolRuntimeContext
from tool_executor.service import ToolExecutionService

service = ToolExecutionService.from_config()
ctx = ToolRuntimeContext()
result = service.invoke(
    tool_name="load_problem",
    arguments={"problem_path": "examples/problems/two_sum.json"},
    context=ctx,
)

if not result.success:
    raise RuntimeError(result.error.message)

print(result.output["slug"])
```

## 5. 测试范围

`tests/tool_executor/` 覆盖：

- 注册表/路由/执行器核心能力
- 配置加载（含默认 `v2` 配置）
- 内置适配器行为
- `ToolExecutionService` 调用链路
- shell 工具适配与审批约束
