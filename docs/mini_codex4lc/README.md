# mini_codex4lc（v2）

`mini_codex4lc` 是仓库内独立的单 Agent 项目，当前采用：

- 单 ReAct loop（无硬编码状态机）
- Tool Executor 统一工具路由
- 提示词组件化（支持 profile 切换与 A/B 实验）
- 本地验证 + 可选对拍 + 可选在线提交

## 1. 运行闭环

核心闭环：

1. 构建 system/user 上下文；
2. 模型输出 `tool_call` 或 `final_answer`；
3. 若为 `tool_call`，执行工具并回灌观测；
4. 若为 `final_answer`，做本地校验，失败则继续修复；
5. 预算内循环直至结束。

补充：

- `run` 与 `run-online` 共享同一条 `MiniCodexRunner` 主链路。
- `run-online` 会额外要求在线提交结果 `accepted=true` 才允许成功结束。

## 2. 主 Agent 工具白名单

主 Agent 工具白名单已外置到配置文件，默认路径：

- `src/mini_codex4lc/resources/tool_allowlist.v2.json`

默认 profile（`default`）包含以下工具：

- `template_retrieve`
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
- `retrieve_memories`

说明：

- `workspace_leetcode_run` 与 `workspace_leetcode_submit` 已接入单 Agent 循环，可形成“本地运行 -> 在线提交 -> 反馈修复”的闭环。

## 3. Prompt 组件化与 A/B

默认配置：

- `src/mini_codex4lc/prompts/config.json`

支持：

- 组件化 profile（`react_loop_system_core` 等）
- 每个 profile 均由组件化模板拼装，运行时自动注入工具目录

环境变量：

- `MC4LC_PROMPT_PROFILE`
- `MC4LC_PROMPT_CONFIG_PATH`

## 4. 输出产物

输出目录：`outputs/mini_codex4lc/<slug>/<run_id>/`

主要文件：

- `solution.py`
- `react_trace.jsonl`
- `react_trace.json`
- `run_summary.json`
- `logs/run.jsonl`（启用时）
- `online_submission_agent.json`（调用在线提交工具后）

## 5. 相关文档

- 运行契约：`docs/mini_codex4lc/runtime_contract.md`
- Prompt 契约：`docs/mini_codex4lc/prompt_contract.md`
- 环境变量：`docs/mini_codex4lc/ENV.md`
- 回归矩阵：`docs/mini_codex4lc/regression_matrix.md`
- Tool Executor：`docs/tool_executor/`

## 6. Runner 解耦结构

`MiniCodexRunner` 当前只保留主循环编排职责，细分模块如下：

- `tool_catalog.py`：工具名 canonical 化、allowlist 读取、可用工具目录构建。
- `runtime_helpers.py`：参数归一化、working_state 更新、观测摘要压缩。
- `runtime_io.py`：运行产物落盘、workspace 代码读写、runtime context 注入。
- `risk_tracker.py`：风险指标累加与导出。

这样做的目标是降低 `runner.py` 的修改半径，便于后续把工具策略、状态摘要和 IO 审计独立迭代。
