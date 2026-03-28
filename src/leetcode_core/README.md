# leetcode_core 🔗

`leetcode_core` 是仓库里专门处理 LeetCode 业务的核心层。

它把“拉题、归一化、竞赛抓取、提交、状态查询”这些逻辑从 Agent 项目里抽离出来，避免业务编排与站点交互耦合在一起。

## 这个项目负责什么

- 从 `leetcode.cn` 拉取题目。
- 把原始题目信息归一化为本仓库统一字段。
- 抓取近期竞赛并批量落盘缓存。
- 从运行产物准备提交代码。
- 发起提交并查询在线评测状态。

## 核心模块

- `sync.py`
  - 单题拉取、归一化、缓存落盘。
- `contest_sync.py`
  - 竞赛抓取与批量题目同步。
- `submit.py`
  - 提交准备、真实提交、状态查询。
- `model/`
  - LeetCode 业务域 dataclass 模型。

## 常见调用方

- `leetcode-ma fetch-leetcode`
- `leetcode_multi_agent` 的拉题与提交工具
- `mini_codex4lc` 的在线运行与提交工具
- Web API 中的 LeetCode 拉题、运行、提交接口
- 竞赛抓取脚本

## 文档导航

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
  - 模块边界、归一化流程、提交链路说明。
- [docs/api_contract.md](docs/api_contract.md)
  - 对外 API、输入输出与稳定字段说明。

## 测试

- `tests/leetcode_core/test_sync.py`
- `tests/leetcode_core/test_submit.py`
- `tests/leetcode_core/test_contest_sync.py`

如果你要新增 LeetCode 站点能力，优先放在这里，而不是直接散落到 Agent、Web 或 benchmark 代码里。
