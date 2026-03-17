# 架构说明（按 `src` 项目）

## 1. `src` 项目总览

| 项目目录 | 角色 | 对外能力 |
| --- | --- | --- |
| `src/execution/` | 独立执行与沙盒包 | 代码评测执行、测试脚本执行、`nsjail/process` 运行、统一执行错误语义 |
| `src/leetcode_core/` | LeetCode 核心业务包 | 拉题、归一化、缓存、半自动提交、提交状态查询 |
| `src/activity_log/` | 通用日志包 | 结构化事件、JSONL 输出、SQLite 事件存储 |
| `src/tool_executor/` | 工具执行基础设施包 | 配置驱动注册、工具路由、审批/沙箱/重试编排、统一工具调用协议（v2） |
| `src/leetcode_multi_agent/` | 核心业务编排包 | 多 Agent 编排、评分融合、记忆检索、存储、CLI，对 `leetcode_core` 发起调用 |
| `src/leetcode_ma_webui/` | Web UI 包 | Flask API + 轻量前端页面，调用核心业务流程 |

## 2. `src/execution/`（执行与沙盒）

核心文件：

- `service.py`：`ExecutionService` 协议与默认实现 `SandboxExecutionService`
- `policy.py`：策略解析与装配
- `errors.py`：错误类型导出
- `sandbox_runner.py`：`process/nsjail` 进程级执行
- `code_runner.py`：候选代码评测执行（harness + payload）
- `test_script_runner.py`：测试生成脚本执行
- `model/`：执行域 dataclass 模型统一管理

设计目标：

- 作为独立包存在，不依赖 `leetcode_multi_agent` 编排实现。
- 对上层只暴露 `ExecutionService` 接口，降低耦合。
- 在 rootless 主机可运行（`LMA_SANDBOX_ROOTLESS_COMPAT=1`）。

## 3. `src/leetcode_multi_agent/`（核心业务）

### 3.1 编排与 Agent

- `orchestrator.py`：主流程编排器；统一通过 `ToolExecutionService` 调用工具层（题目加载、执行、检索、趋势查询）。
- `agents/solver.py`：生成候选解法与代码。
- `agents/reviewer.py`：审查候选并生成复测策略。
- `agents/generated_test_agent.py`：生成测试脚本并调用执行服务产出扩展测试。
- `agents/score_agent.py`：上下文感知评分。
- `agents/note_writer.py`：模板卡片与复盘总结。

### 3.2 业务支撑模块

- `scoring.py`：规则评分、投票、融合。
- `storage.py`：SQLite 持久化（runs/notes/scorecards/memories）。
- `model/`：统一数据模型层（dataclass 一类一文件）。
- `aop/`：轻量拦截层（装饰器 + payload 拦截器）。
- `errors/`：统一自定义异常（LLM/Prompt/Protocol）。
- `llm.py`：OpenAI 兼容后端（当前对接本地 Ollama）。
- `config.py`：环境变量与配置加载。
- `cli.py`：`leetcode-ma` 命令入口。
- `protocols/`：各 Agent 返回协议解析与归一化（单一真源）。

### 3.3 日志能力（跨项目）

- 统一由 `src/activity_log/logger.py` 提供。
- `leetcode_multi_agent`、`execution`、`leetcode_core` 均复用同一日志协议与存储机制。

## 4. `src/leetcode_core/`（LeetCode 业务核心）

- `sync.py`：`leetcode.cn` GraphQL 拉题、题目归一化、缓存落盘。
- `submit.py`：提交代码构造、人工确认 token、提交与状态查询。

边界约束：

- `leetcode_core` 不依赖 `leetcode_multi_agent` 编排逻辑。
- `leetcode_multi_agent` 与 `leetcode_ma_webui` 通过接口调用 `leetcode_core`。

## 5. `src/activity_log/`（日志基础设施）

- `logger.py`：统一事件日志接口（`EventLogger`）。
- `SQLiteEventStore`：轻量数据库日志落盘与查询。
- `create_run_event_logger` / `create_component_event_logger`：运行级与组件级日志器工厂。

## 6. `src/leetcode_ma_webui/`（Web 前端）

- `app.py`：`leetcode-ma-web` 启动入口。
- `api.py`：HTTP 路由。
- `services.py`：调用核心业务层与 `ToolExecutionService`。
- `static/`：`index.html` / `app.js` / `styles.css`。

边界约束：

- Web 层不实现业务逻辑，只做参数编排和结果展示。
- 业务语义由 `leetcode_multi_agent` 保持单一来源。

## 7. 依赖方向

标准依赖方向：

1. `leetcode_ma_webui -> leetcode_multi_agent`
2. `leetcode_ma_webui -> leetcode_core`
3. `leetcode_ma_webui -> tool_executor`
4. `leetcode_multi_agent -> tool_executor`
5. `tool_executor -> leetcode_core`
6. `tool_executor -> execution`
7. `tool_executor -> leetcode_multi_agent(model/config/storage)`
8. `leetcode_multi_agent -> activity_log`
9. `execution -> activity_log`
10. `leetcode_core -> activity_log`
11. `execution` 不反向依赖 `leetcode_multi_agent` 的编排模块

这样可以保证：

- 执行层可独立测试与替换。
- LeetCode 业务逻辑集中，减少重复实现。
- 核心业务和 UI 层都通过稳定接口调用执行能力。
- 日志语义跨项目统一，可按 SQLite 事件表进行回放与检索。

## 8. 主流程（含 Reviewer/TestAgent 闭环）

1. 读取题目并初始化运行上下文。
2. RAG 检索历史记忆。
3. 多 Solver 生成候选代码。
4. 调用执行服务跑基础样例。
5. Reviewer 审查并生成测试请求。
6. TestAgent 生成脚本并通过执行服务产出扩展测试。
7. 扩展测试执行并复审，可多轮闭环。
   - `reassess` 阶段通过 AOP 拦截器自动压缩 `ext_run` 上下文，仅保留统计指标 + top-k 失败样例摘要。
8. ScoreAgent + 规则评分融合。
   - 评分输入中的 `test_rounds` 采用摘要形式（统计 + 失败样例 top-k），避免超大上下文。
9. 投票选优，落盘产物并写入数据库。
10. 输出结构化日志和复盘笔记。

## 9. 测试结构（与 `src` 对应）

- `tests/contracts/`：协议合约测试（字段、版本、兼容性）
- `tests/activity_log/`：`src/activity_log/` 测试
- `tests/execution/`：`src/execution/` 相关测试
- `tests/leetcode_core/`：`src/leetcode_core/` 测试
- `tests/pipeline/`：`src/leetcode_multi_agent/orchestrator.py` 主流程测试
- `tests/webui/`：`src/leetcode_ma_webui/` API 与静态资源测试

## 10. 协议版本

- `v1`：冻结基线（Git Tag：`v1.0.0`）
- `v2`：当前新增协议版本（包含 `tool_executor` 协议）
- 详见：`docs/leetcode_multi_agent/interfaces/versioning.md`
