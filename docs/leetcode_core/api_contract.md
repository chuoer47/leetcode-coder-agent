# leetcode_core 接口契约

## 1. sync.py

### `extract_leetcode_slug(url_or_slug: str) -> str`

- 输入：`leetcode.cn` URL 或 slug。
- 输出：标准化 slug（小写）。
- 失败：非 `leetcode.cn`、空输入、路径不合法时抛 `ValueError`。

### `fetch_leetcode_cn_question(slug, timeout_seconds=30.0, event_logger=None) -> dict`

- 行为：调用 GraphQL 拉取题目信息。
- 日志事件：
  - `leetcode_core.fetch_question.start`
  - `leetcode_core.fetch_question.end`

### `normalize_leetcode_cn_question(question: dict) -> dict`

- 行为：将原始题目结构转换为项目归一化格式（`v1`）。
- 失败：关键字段缺失、示例提取失败时抛异常。

### `fetch_normalize_and_cache(..., event_logger=None) -> LeetCodeCacheResult`

- 行为：拉题 + 归一化 + 缓存写入。
- 缓存路径：
  - `raw/<slug>.raw.json`
  - `normalized/<slug>.json`
- 日志事件：
  - `leetcode_core.fetch_normalize.start`
  - `leetcode_core.fetch_normalize.end`

## 2. submit.py

### `prepare_submission_from_output(..., event_logger=None) -> PreparedSubmission`

- 行为：从运行产物构建可提交代码与确认 token。
- 日志事件：
  - `leetcode_core.prepare_submission.start`
  - `leetcode_core.prepare_submission.end`

### `submit_leetcode_cn_solution(..., event_logger=None) -> dict`

- 行为：调用提交通道，返回 `submission_id` 与状态查询链接。
- 日志事件：
  - `leetcode_core.submit.start`
  - `leetcode_core.submit.end`

### `check_leetcode_cn_submission(..., event_logger=None) -> dict`

- 行为：查询提交状态。
- 日志事件：
  - `leetcode_core.submission_status.start`
  - `leetcode_core.submission_status.end`
