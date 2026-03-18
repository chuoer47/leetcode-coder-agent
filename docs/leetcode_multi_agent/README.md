# LeetCode Multi Agent 核心文档索引

本目录对应 `src/leetcode_multi_agent/` 核心业务包。

## 目录内容

- `ARCHITECTURE.md`
  - 按 `src` 项目划分的系统架构
  - 模块边界、依赖方向、主流程
- `USAGE.md`
  - 环境配置与 CLI 使用
  - 运行、拉题、提交、日志、测试命令
- `ENV.md`
  - `LMA_*` 命名空间
  - `.env.leetcode_multi_agent` 加载顺序与默认路径
- `PROMPTS.md`
  - 提示词模板目录结构
  - profile 配置与切换方式
- `interfaces/`
  - `agent_protocol.md`
  - `reviewer_test_loop.md`
  - `scoring_contract.md`
  - `storage_schema.md`
  - `logging_contract.md`
  - `leetcode_sync_contract.md`
  - `leetcode_submit_contract.md`
  - `versioning.md`

## 相关代码

- `src/leetcode_multi_agent/orchestrator.py`
- `src/leetcode_multi_agent/agents/*`
- `src/leetcode_multi_agent/scoring.py`
- `src/leetcode_multi_agent/storage.py`
- `src/leetcode_multi_agent/model/*`
- `src/leetcode_multi_agent/prompts/*`
- `src/leetcode_multi_agent/cli.py`
