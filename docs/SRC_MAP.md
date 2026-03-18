# `src` 项目映射

本文档用于从代码目录快速定位对应职责与接口文档。

## 1. `src/execution/`

职责：统一代码执行与沙盒隔离。

关键文件：

- `service.py`：执行服务接口
- `policy.py`：执行运行参数与沙盒策略
- `errors.py`：执行错误类型
- `sandbox_runner.py`：进程与 `nsjail` 执行
- `code_runner.py`：题解评测执行
- `test_script_runner.py`：测试脚本执行
- `duel_case_generator.py`：对拍样例生成
- `duel_runner.py`：candidate/oracle 对拍执行
- `model/`：执行域 dataclass 模型统一目录

对应文档：

- `docs/execution/execution_service_contract.md`
- `docs/execution/sandbox_contract.md`
- `docs/execution/runner_contract.md`
- `docs/execution/duel_tools_contract.md`
- `docs/execution/shell_tools_contract.md`

## 2. `src/leetcode_core/`

职责：LeetCode 业务核心（拉题、归一化、提交流程）。

关键文件：

- `sync.py`：拉题、解析归一化、缓存落盘
- `submit.py`：半自动提交、状态查询
- `model/`：LeetCode 核心 dataclass 模型目录

对应文档：

- `docs/leetcode_core/README.md`
- `docs/leetcode_core/api_contract.md`

## 3. `src/activity_log/`

职责：跨项目复用的结构化日志与存储工具。

关键文件：

- `logger.py`：事件日志器、JSONL 写入、SQLite 存储

对应文档：

- `docs/activity_log/README.md`
- `docs/activity_log/logging_contract.md`

## 4. `src/leetcode_multi_agent/`

职责：核心业务编排与 Agent 协作。

关键文件：

- `orchestrator.py`：主流程
- `agents/`：Solver/Reviewer/Test/Score/Note
- `scoring.py`：规则评分与融合
- `storage.py`：SQLite 持久化
- `model/`：统一数据模型（dataclass，一类一文件）
- `aop/`：轻量拦截层（装饰器 + reassess 上下文压缩策略）
- `errors/`：统一自定义异常定义
- `cli.py`：命令行入口

对应文档：

- `docs/leetcode_multi_agent/ARCHITECTURE.md`
- `docs/leetcode_multi_agent/interfaces/agent_protocol.md`
- `docs/leetcode_multi_agent/interfaces/reviewer_test_loop.md`
- `docs/leetcode_multi_agent/interfaces/scoring_contract.md`
- `docs/leetcode_multi_agent/interfaces/storage_schema.md`

## 5. `src/leetcode_ma_webui/`

职责：Web API 与前端页面。

关键文件：

- `app.py`：启动入口
- `api.py`：接口路由
- `services.py`：服务封装
- `static/`：页面静态资源

对应文档：

- `docs/leetcode_ma_webui/WEBUI.md`
- `docs/leetcode_ma_webui/webui_contract.md`

## 6. 测试目录映射

- `tests/contracts/` <-> 协议层（`src/leetcode_multi_agent/protocols/`）
- `tests/activity_log/` <-> `src/activity_log/`
- `tests/execution/` <-> `src/execution/`
- `tests/leetcode_core/` <-> `src/leetcode_core/`
- `tests/pipeline/` <-> `src/leetcode_multi_agent/orchestrator.py`
- `tests/webui/` <-> `src/leetcode_ma_webui/`
- `tests/tool_executor/` <-> `src/tool_executor/`
- `tests/mini_codex4lc/` <-> `src/mini_codex4lc/`
- `tests/leetcode_multi_agent/` <-> `src/leetcode_multi_agent/`

## 7. `src/tool_executor/`

职责：统一 Tool 执行基础设施（配置注册、路由、执行编排）。

关键文件：

- `model/`：Tool 调用协议模型（v2）
- `registry.py`：工具注册与索引
- `router.py`：工具调用路由
- `executor.py`：审批/沙箱/重试/降级编排
- `loader.py`：配置文件加载注册
- `adapters.py`：现有工具适配
- `config/tools.v2.json`：默认工具注册配置
- `service.py`：面向 Agent 的调用入口

对应文档：

- `docs/tool_executor/README.md`
- `docs/tool_executor/tool_executor_contract.md`

## 8. `src/mini_codex4lc/`

职责：单 Agent MVP（`6状态机 + ReAct + Tool Executor`）。

关键文件：

- `runner.py`：状态机主流程编排
- `state_machine.py`：状态定义与迁移边界
- `react_agent.py`：状态内 ReAct 决策
- `gateway.py`：工具调用网关（复用 `tool_executor`）
- `protocol.py`：状态动作协议解析
- `prompts/`：提示词配置与模板
- `model/`：运行态 dataclass 模型
- `cli.py`：命令行入口

对应文档：

- `docs/mini_codex4lc/README.md`
- `docs/mini_codex4lc/runtime_contract.md`
- `docs/mini_codex4lc/prompt_contract.md`

## 9. 共享基础设施文档

共享模块（`execution` / `tool_executor` / `activity_log` / `leetcode_core`）的跨项目边界文档：

- `docs/shared/README.md`
- `docs/shared/environment_boundary.md`
