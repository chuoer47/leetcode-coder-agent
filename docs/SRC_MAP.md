# src / docs / tests 映射表 🧭

本文档用于快速回答三个问题：

1. 代码在哪？
2. 项目文档在哪？
3. 对应测试在哪？

## 1. `src/activity_log/`

- 项目说明：`src/activity_log/README.md`
- 详细文档：`src/activity_log/docs/`
- 对应测试：`tests/activity_log/`
- 关键词：structlog、结构化日志、JSONL、SQLite 事件存储
- 核心文件：`event_logger.py`、`setup.py`、`sqlite_store.py`、`utils.py`

## 2. `src/execution/`

- 项目说明：`src/execution/README.md`
- 详细文档：`src/execution/docs/`
- 对应测试：`tests/execution/`
- 关键词：代码执行、沙盒、对拍、shell 工具、workspace 工具
- 子包结构：`model/`、`sandbox/`、`runners/`、`shell_tools/`、`workspace_tools/`、`search_tools/`

## 3. `src/core/`

- 项目说明：`src/core/README.md`
- 详细文档：`src/core/docs/`
- 对应测试：`tests/core/`
- 关键词：拉题、归一化、竞赛抓取、在线提交

## 4. `src/tool_executor/`

- 项目说明：`src/tool_executor/README.md`
- 详细文档：`src/tool_executor/docs/`
- 对应测试：`tests/tool_executor/`
- 关键词：工具注册、路由、执行编排、`@tool_method` 装饰器、模板检索子代理
- 子包结构：`model/`

## 5. `src/multi_agent/`

- 项目说明：`src/multi_agent/README.md`
- 详细文档：`src/multi_agent/docs/`
- 对应测试：
  - `tests/multi_agent/`
  - `tests/pipeline/`
  - `tests/contracts/`
- 关键词：多 Agent 编排、评分、存储、RAG、闭环测试、Pydantic 模型、Schema 注入
- 子包结构：`model/`、`agents/`、`protocols/`、`llm/`、`scoring/`、`io/`、`aop/`、`prompts/`

## 6. `src/react_agent/`

- 项目说明：`src/react_agent/README.md`
- 详细文档：`src/react_agent/docs/`
- 对应测试：`tests/react_agent/`
- 关键词：单 ReAct Agent、工具调用、局部修复、在线提交、Pydantic 模型
- 子包结构：`model/`、`llm/`、`tools/`、`loop/`、`loop/runtime/`、`prompts/`

## 7. `src/benchmark/`

- 项目说明：`src/benchmark/README.md`
- 详细文档：`src/benchmark/docs/`
- 对应测试：`tests/benchmark/`
- 关键词：baseline、benchmark、指标、实验记录、报告生成

## 8. `src/webui/`

- 项目说明：`src/webui/README.md`
- 详细文档：`src/webui/docs/`
- 对应测试：`tests/webui/`
- 关键词：Streamlit Web 工作台、运行入口、Dashboard、Run、LeetCode、Benchmark、Records、Config
- 子包结构：`components/`、`pages/`、`react_agent_api/`

## 9. 仓库级资源

- 模板库：`templates/`
- 示例题：`examples/problems/`
- 数据缓存：`data/`
- 运行产物：`outputs/`
- 仓库级文档：`docs/`
