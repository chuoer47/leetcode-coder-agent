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

对应文档：

- `docs/execution/execution_service_contract.md`
- `docs/execution/sandbox_contract.md`
- `docs/execution/runner_contract.md`

## 2. `src/leetcode_core/`

职责：LeetCode 业务核心（拉题、归一化、提交流程）。

关键文件：

- `sync.py`：拉题、解析归一化、缓存落盘
- `submit.py`：半自动提交、状态查询

对应文档：

- `docs/leetcode_multi_agent/interfaces/leetcode_sync_contract.md`
- `docs/leetcode_multi_agent/interfaces/leetcode_submit_contract.md`

## 3. `src/leetcode_multi_agent/`

职责：核心业务编排与 Agent 协作。

关键文件：

- `orchestrator.py`：主流程
- `agents/`：Solver/Reviewer/Test/Score/Note
- `scoring.py`：规则评分与融合
- `storage.py`：SQLite 持久化
- `logging_utils.py`：结构化日志
- `model/`：统一数据模型（dataclass，一类一文件）
- `leetcode_sync.py`：兼容调用层（转发到 `leetcode_core.sync`）
- `leetcode_submit.py`：兼容调用层（转发到 `leetcode_core.submit`）
- `cli.py`：命令行入口

对应文档：

- `docs/leetcode_multi_agent/ARCHITECTURE.md`
- `docs/leetcode_multi_agent/interfaces/agent_protocol.md`
- `docs/leetcode_multi_agent/interfaces/reviewer_test_loop.md`
- `docs/leetcode_multi_agent/interfaces/scoring_contract.md`
- `docs/leetcode_multi_agent/interfaces/storage_schema.md`
- `docs/leetcode_multi_agent/interfaces/logging_contract.md`
- `docs/leetcode_multi_agent/interfaces/leetcode_sync_contract.md`
- `docs/leetcode_multi_agent/interfaces/leetcode_submit_contract.md`

## 4. `src/leetcode_ma_webui/`

职责：Web API 与前端页面。

关键文件：

- `app.py`：启动入口
- `api.py`：接口路由
- `services.py`：服务封装
- `static/`：页面静态资源

对应文档：

- `docs/leetcode_ma_webui/WEBUI.md`
- `docs/leetcode_ma_webui/webui_contract.md`

## 5. 测试目录映射

- `tests/contracts/` <-> 协议层（`src/leetcode_multi_agent/protocols/`）
- `tests/execution/` <-> `src/execution/`
- `tests/pipeline/` <-> `src/leetcode_multi_agent/orchestrator.py`
- `tests/integration/` <-> 跨模块集成流程
- `tests/webui/` <-> `src/leetcode_ma_webui/`
