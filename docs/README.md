# 文档总览

当前文档按项目拆分为八个主目录：

- `docs/leetcode_multi_agent/`：核心业务文档（编排、Agent、协议、使用）
- `docs/execution/`：执行与沙盒文档（`ExecutionService`、Runner、Sandbox）
- `docs/leetcode_ma_webui/`：WebUI 文档（页面说明与 API 协议）
- `docs/leetcode_core/`：LeetCode 核心业务文档（拉题、归一化、提交流程）
- `docs/activity_log/`：通用日志项目文档（结构化日志、SQLite 存储）
- `docs/tool_executor/`：工具执行器文档（注册、路由、执行编排、v2 协议）
- `docs/mini_codex4lc/`：单 Agent MVP 文档（Planner + ReAct + Tool Executor）
- `docs/shared/`：共享基础设施层文档（环境边界、依赖方向）

补充说明：

- `docs/SRC_MAP.md` 可用于从 `src/*` 快速定位对应文档与测试目录。

辅助文档：

- `docs/SRC_MAP.md`：`src` 目录到文档映射
- `docs/DEVELOPMENT_LOG.md`：开发过程记录
- `docs/RUN_REPORT.md`：测试与运行报告

环境模板：

- `.env.leetcode_multi_agent.example`
- `.env.mini_codex4lc.example`
