# mini_codex4lc 子页面接口协议（v2）

## 1. 基本说明

- 代码位置：`src/leetcode_ma_webui/mini_codex4lc/`
- 页面前缀：`/mini-codex4lc/`
- API 前缀：`/mini-codex4lc/api/`
- 成功包络：`{"ok": true, "data": ...}`
- 失败包络：`{"ok": false, "error": {"type": "...", "message": "..."}}`

## 2. 接口列表

### 2.1 `GET /mini-codex4lc/api/health`

用途：检查服务是否启动。

返回：

- `status`
  - 固定为 `up`。
- `schema_version`
  - 当前接口版本。

### 2.2 `POST /mini-codex4lc/api/run`

用途：运行单题。

关键请求字段：

- `problem_path`
- `backend`
- `model`
- `debug`
- `max_steps`
- `max_tool_errors`
- `enable_duel`
- `memory_top_k`

返回：`SingleRunSummary` 的字典结构。

### 2.3 `POST /mini-codex4lc/api/fetch-leetcode`

用途：拉取并归一化单道 LeetCode 题目。

关键请求字段：

- `url`
- `refresh`
- `timeout`
- `cache_dir`
- `output`

返回：

- `slug`
- `title`
- `tests_count`
- `raw_path`
- `normalized_path`
- `cache_hit`

### 2.4 `POST /mini-codex4lc/api/run-leetcode`

用途：拉题后直接运行。

返回：

- `fetch`
  - 拉题结果。
- `summary`
  - 单 Agent 运行摘要。

### 2.5 `POST /mini-codex4lc/api/prepare-submit`

用途：从输出目录生成可提交代码，但不真正提交。

### 2.6 `POST /mini-codex4lc/api/submit-leetcode-auto`

用途：从输出目录自动准备并真实提交。

关键请求字段：

- `output_dir`
- `url_or_slug` / `url`
- `lang`
- `timeout`
- `wait`
- `poll_interval`
- `max_polls`

返回：

- `prepared`
- `submitted`
- `status`（若开启轮询）

### 2.7 `GET /mini-codex4lc/api/submission-status`

用途：查询提交状态。

关键请求字段：

- `slug`
- `submission_id`
- `timeout`

## 3. 错误语义

- 参数缺失或路径不存在：HTTP `400`
- 运行期异常：HTTP `500`
- 错误类型来自服务端异常类名
