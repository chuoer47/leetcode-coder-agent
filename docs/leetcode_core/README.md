# leetcode_core 文档

`leetcode_core` 是 LeetCode 相关业务的统一核心层。

## 1. 模块范围

- `sync.py`
  - 单题拉取、归一化、缓存落盘。
- `contest_sync.py`
  - 竞赛抓取、竞赛缓存、最近 regular contest 聚合。
- `submit.py`
  - 从运行产物准备提交、发起提交、查询状态。
- `model/`
  - 统一 dataclass 模型目录。

## 2. 设计原则

- 不依赖 `leetcode_multi_agent` 或 `mini_codex4lc` 业务编排。
- 允许被 CLI、Web、脚本直接调用。
- 失败即抛异常，不做 stub。
- 关键动作接入 `activity_log`。

## 3. 推荐阅读

1. `docs/leetcode_core/api_contract.md`
2. `src/leetcode_core/sync.py`
3. `src/leetcode_core/contest_sync.py`
4. `src/leetcode_core/submit.py`

## 4. 对应测试

- `tests/leetcode_core/test_sync.py`
- `tests/leetcode_core/test_submit.py`
- `tests/leetcode_core/test_contest_sync.py`
