# Shared 基础设施层文档

本目录记录同仓双项目共享的基础设施层约束，避免 `leetcode_multi_agent` 与 `mini_codex4lc` 在文档上相互耦合。

共享层范围：

- `src/tool_executor/`
- `src/execution/`
- `src/activity_log/`
- `src/leetcode_core/`

依赖方向：

- `leetcode_multi_agent -> shared`
- `mini_codex4lc -> shared`
- `leetcode_ma_webui -> leetcode_multi_agent + leetcode_core`

文档索引：

- `environment_boundary.md`：环境变量与环境文件边界规范
- `docs/tool_executor/*`：工具执行器协议
- `docs/execution/*`：执行与沙盒协议
- `docs/activity_log/*`：日志协议
- `docs/leetcode_core/*`：LeetCode 核心协议
