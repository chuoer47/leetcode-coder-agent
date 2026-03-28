# tool_executor 🧰

`tool_executor` 是仓库内所有 Agent 工具调用的统一入口。

它的职责不是实现每个工具，而是把“工具注册、工具查找、工具路由、执行编排、统一返回协议”这几件事集中管理起来。

## 三层设计

- `ToolRegistry`
  - 统一维护工具注册信息。
- `ToolRouter`
  - 解析工具名并决定路由目标。
- 执行编排层
  - 对系统操作类工具统一处理审批、沙盒、策略和错误语义。

## 这个项目负责什么

- 从配置文件加载工具定义。
- 统一工具调用协议与错误模型。
- 对接 `execution`、`leetcode_core`、`leetcode_multi_agent` 等现有能力。
- 为 Agent 暴露稳定的工具目录，而不是让业务层自己硬连各种工具函数。
- 提供模板检索子流程 `template_retrieve`。

## 当前已接入的工具类别

- 题目与执行
- workspace 工具
- LeetCode 工具
- shell 工具
- 搜索工具
- 记忆与趋势工具
- 模板检索工具

## 扩展方式

1. 在 `config/tools.v2.json` 中声明工具。
2. 在 `adapters.py` 或相关执行层补上适配实现。
3. 保持返回结果符合统一 `ToolCallResult` 协议。
4. 补充测试与文档。

## 文档导航

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
  - 三层工具系统的整体架构与依赖边界。
- [docs/tool_executor_contract.md](docs/tool_executor_contract.md)
  - 工具调用协议。
- [docs/template_library_contract.md](docs/template_library_contract.md)
  - 模板检索工具契约。
- [../execution/docs/shell_tools_contract.md](../execution/docs/shell_tools_contract.md)
  - 只读 shell 工具约束。
- [../execution/docs/workspace_tools_contract.md](../execution/docs/workspace_tools_contract.md)
  - workspace 工具契约。

## 关键代码

- `registry.py`
- `router.py`
- `executor.py`
- `loader.py`
- `service.py`
- `adapters.py`
- `template_scout.py`
- `config/tools.v2.json`

## 测试

- `tests/tool_executor/`

如果你要改的是“Agent 怎么决定调用什么工具”，那属于 Agent 项目；如果你要改的是“工具系统如何注册、路由和执行”，就在这里改。
