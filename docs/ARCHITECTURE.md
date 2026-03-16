# 架构说明

## 目标

构建一个可运行、可复盘、可扩展的多智能体刷题系统，重点覆盖：

1. 多候选求解与选优。
2. 审查驱动测试闭环。
3. 上下文感知评分。
4. 记忆检索与沉淀。

## 核心组件

### 1. 编排器（Orchestrator）

文件：`src/leetcode_multi_agent/orchestrator.py`

职责：

- 题目加载与运行上下文初始化。
- 执行 RAG 检索。
- 执行 Solver 候选流程（串行或并行）。
- 驱动 Reviewer/TestAgent 闭环。
- 驱动 ScoreAgent 融合评分。
- 投票选优与最终产物落盘。
- 写入 SQLite（运行、评分、记忆）。

### 2. Agent 层

目录：`src/leetcode_multi_agent/agents/`

- `solver.py`
  - 输入：题目 + profile + 检索记忆。
  - 输出：思路、复杂度、代码。
- `reviewer.py`
  - 输入：代码与执行结果。
  - 输出：风险评估、是否修订、测试请求、复审结果。
- `generated_test_agent.py`
  - 输入：Reviewer 测试请求。
  - 输出：测试脚本 + 生成数据集 + 测试计划。
- `score_agent.py`
  - 输入：题目约束、复杂度、执行结果、风险上下文。
  - 输出：结构化评分与置信度。
- `note_writer.py`
  - 输入：最终代码与结果。
  - 输出：模板卡片和复盘笔记。

### 3. 工具层

目录：`src/leetcode_multi_agent/tools/`

- `code_runner.py`：执行候选代码并返回结构化测试结果。
- `test_script_runner.py`：执行测试生成脚本并产出测试数据。

### 4. 评分层

文件：`src/leetcode_multi_agent/scoring.py`

- 规则评分（可解释、稳定）。
- ScoreAgent 评分融合（可感知题目上下文）。
- 投票分生成与 Tie-Break。

### 5. 存储层

文件：`src/leetcode_multi_agent/storage.py`

核心表：

- `runs`
- `notes`
- `scorecards`
- `memories`

### 6. 日志层

文件：`src/leetcode_multi_agent/logging_utils.py`

能力：

- 控制台日志 + `data/logs/app.log` 滚动日志。
- 运行级结构化事件日志：`outputs/<slug>/<run_id>/logs/run.jsonl`。
- 统一事件字段（`schema_version=v1`），支持 `run/candidate/agent/llm` 链路追踪。
- 支持 Prompt/响应的 `off/hash/preview` 记录模式，默认脱敏记录。

### 7. LeetCode 同步层

文件：`src/leetcode_multi_agent/leetcode_sync.py`

能力：

- 从 `leetcode.cn` GraphQL 拉取题目原始数据。
- 归一化为系统 `Problem` 可消费格式。
- 本地缓存原始与归一化文件，支持增量复用。

### 8. Web 前端层

目录：`src/leetcode_ma_webui/`

能力：

- 提供轻量控制台页面（原生 HTML/CSS/JS）。
- 提供独立 API 层（Flask），统一调用服务层。
- 服务层仅复用现有核心流程，不侵入 Agent 业务逻辑。
- 输出统一响应包络（`ok/data` 或 `ok/error`），便于前端展示和调试。

### 9. LeetCode 半自动提交层

文件：`src/leetcode_multi_agent/leetcode_submit.py`

能力：

- 从 `output_dir` 自动读取 `solution.py` 与 `run_summary.json`。
- 按 `function_name` 自动封装 `class Solution` 方法签名，生成可提交代码。
- 通过 `confirm_token + confirm=true` 实现人工确认门禁，避免误提交。
- 基于 `Cookie + CSRF` 调用 `leetcode.cn` 提交接口并查询评测状态。

### 10. 执行沙盒层（nsjail）

文件：

- `src/execution/sandbox_runner.py`
- `src/execution/code_runner.py`
- `src/execution/test_script_runner.py`
- `src/execution/service.py`
- `src/execution/policy.py`

能力：

- 统一执行入口，支持 `auto/process/nsjail` 后端切换。
- 通过 `ExecutionService` 协议注入编排层，Orchestrator 仅调用接口，不依赖底层实现细节。
- 执行配置拆分为 `AgentRuntimeSettings + SandboxPolicy`，不再将全量 `Settings` 透传到执行层。
- `nsjail` 模式下施加资源与隔离限制：
  - `time_limit`
  - `rlimit_as`（内存）
  - `rlimit_cpu`
  - `rlimit_nproc`
  - `rlimit_nofile`
  - 严格模式可选禁网（`iface_no_lo`）
- 支持 `rootless_compat`：
  - 默认开启（兼容无特权宿主机）
  - 关闭后启用更严格隔离（含 `chroot` / 网络隔离）
- 统一执行错误类型：`sandbox_config / timeout / runtime`，减少字符串硬编码分支。
- 评测代码与测试生成脚本都走同一套沙盒策略。

## 主流程（含闭环）

1. 读取题目。
2. RAG 检索历史记忆。
3. 多 Solver 生成候选。
4. 基础样例执行。
5. Reviewer 审查并生成测试请求。
6. TestAgent 生成脚本并自动生成扩展测试数据。
7. 扩展测试执行。
8. Reviewer 复审（可继续下一轮）。
9. ScoreAgent + 规则评分融合。
10. 候选投票选优。
11. 写笔记与记忆入库。
12. 落盘工件与数据库记录。
13. 输出运行级结构化日志，支持按 `run_id` 调试追踪。

## 串行/并行 LLM 调用策略

- 默认：串行 (`LMA_SERIAL_LLM_CALLS=1`)。
- 可选：并行 (`--llm-parallel` 或 `LMA_SERIAL_LLM_CALLS=0`)。
- 设计目的：兼容不支持并行调用的模型服务（如部分 Qwen 接入场景）。

## 协议版本

- 当前接口协议版本：`v1`（已冻结）。
- 详见：`docs/interfaces/versioning.md`。
