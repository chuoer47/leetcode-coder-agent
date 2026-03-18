# LeetCode Multi Agent 文档索引

本目录对应 `src/leetcode_multi_agent/`，只讨论多 Agent 业务本身。

## 1. 文档内容

- `ARCHITECTURE.md`
  - 多 Agent 主流程、模块边界、依赖方向。
- `USAGE.md`
  - 环境配置、CLI 命令、运行方式。
- `ENV.md`
  - `LMA_*` 环境变量和加载顺序。
- `PROMPTS.md`
  - 提示词目录组织和配置方式。
- `interfaces/`
  - 多 Agent 运行协议、评分协议、存储协议、日志协议。

## 2. 不属于本目录的内容

下面这些能力虽然被 `leetcode_multi_agent` 调用，但实现不在本项目目录：

- LeetCode 拉题 / 竞赛抓取 / 提交
  - 看 `docs/leetcode_core/api_contract.md`
- 沙盒 / 对拍 / shell 工具
  - 看 `docs/execution/`
- 工具注册与路由
  - 看 `docs/tool_executor/`
- 通用日志存储
  - 看 `docs/activity_log/`

## 3. 相关代码

- `src/leetcode_multi_agent/orchestrator.py`
- `src/leetcode_multi_agent/agents/`
- `src/leetcode_multi_agent/scoring.py`
- `src/leetcode_multi_agent/storage.py`
- `src/leetcode_multi_agent/model/`
- `src/leetcode_multi_agent/prompts/`
- `src/leetcode_multi_agent/aop/`
- `src/leetcode_multi_agent/errors/`
- `src/leetcode_multi_agent/cli.py`
