# activity_log 📝

`activity_log` 是仓库里的通用日志基础设施项目，负责把"运行中发生了什么"稳定地记录下来。

它不关心 LeetCode 业务本身，只提供可复用的日志能力，供 `multi_agent`、`react_agent`、`execution`、`core`、`benchmark`、`webui` 等项目共享。

## 这个项目解决什么问题

- 给不同项目提供统一的结构化事件模型。
- 同时支持控制台日志、JSONL 落盘、SQLite 事件库存储。
- 为 LLM 输入/输出、代码片段等高风险文本提供 `off/hash/preview` 三种快照模式。
- 让运行记录可以按 `run_id / slug / component / event` 回放和检索。

## 技术栈

- **structlog** — 结构化日志引擎，提供 `bind()`、JSON/控制台渲染、stdlib 集成。
- **stdlib logging** — 控制台输出与滚动文件日志（通过 structlog `ProcessorFormatter` 桥接）。
- **SQLite** — 跨运行事件查询（自研，无成熟替代）。

## 核心能力

- `setup_application_logger`
  - 配置 structlog 全局管线 + 控制台与滚动文件日志。
- `create_run_event_logger`
  - 创建带 `run_id`、`slug` 语义的运行级日志器，支持 per-run JSONL 文件。
- `create_component_event_logger`
  - 创建组件级日志器，适合 `execution`、`tool_executor`、`webui` 等横向模块。
- `EventLogger.event`
  - 写入结构化事件（同时流向 structlog + SQLite + per-run JSONL）。
- `EventLogger.span`
  - 记录 `start/end` 成对事件，并自动统计耗时和异常。
- `SQLiteEventStore`
  - 将事件写入轻量数据库，便于后续查询、筛选、回放。

## 如何使用

这个项目通常不会单独通过 CLI 运行，而是作为其他项目的基础依赖被调用。

常见调用方式：

- 多 Agent 编排层记录运行生命周期。
- 单 ReAct Agent 记录工具调用、模型往返和风险指标。
- 执行层记录沙盒启动、代码运行、对拍结果。
- Web 层记录接口请求、运行入口、错误事件。
- benchmark 记录实验、提交节流、报告生成过程。

## 目录导航

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
  - 说明日志事件模型、落盘后端、工厂函数与接入方式。
- [docs/logging_contract.md](docs/logging_contract.md)
  - 说明事件字段、日志模式、SQLite 存储语义。
- [logger.py](logger.py)
  - 项目核心实现。

## 测试

- `tests/activity_log/test_logger.py`

如果你要改日志字段、落盘方式或查询语义，建议先看架构文档，再看契约文档，最后补测试。
