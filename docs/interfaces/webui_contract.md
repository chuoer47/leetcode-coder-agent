# Web UI 接口协议（v1）

## 1. 基本说明

- 协议版本：`v1`
- 服务入口：`leetcode-ma-web`
- 响应包络（统一）：
  - 成功：`{"ok": true, "data": ...}`
  - 失败：`{"ok": false, "error": {"type": "...", "message": "..."}}`

## 2. 接口列表

### 2.1 `GET /api/health`

响应：

```json
{
  "ok": true,
  "data": {
    "status": "up",
    "schema_version": "v1"
  }
}
```

### 2.2 `POST /api/run`

请求体字段：

- `problem_path`：`string`，必填。
- `backend`：`string`，可选，默认 `openai`。
- `model`：`string`，可选。
- `profiles`：`string | string[]`，可选。
- `rag_top_k`：`int`，可选。
- `llm_parallel`：`bool`，可选。
- `max_test_rounds`：`int`，可选。
- `disable_score_agent`：`bool`，可选。
- `debug`：`bool`，可选。

成功响应 `data`：`ProblemRunSummary`（与 CLI 一致）。

### 2.3 `POST /api/run-all`

请求体字段：

- `problems_dir`：`string`，可选，默认 `examples/problems`。
- 其余字段与 `POST /api/run` 相同。

成功响应 `data`：

```json
{
  "total": 3,
  "failed": 0,
  "passed": 3,
  "items": [
    {
      "run_id": "...",
      "slug": "two-sum",
      "final_passed": true
    }
  ]
}
```

### 2.4 `GET /api/list-runs?limit=20`

查询参数：

- `limit`：`int`，可选，默认 `20`。

成功响应 `data`：运行记录数组（与 `storage.list_recent_runs` 一致）。

### 2.5 `GET /api/score-trend?limit=30`

查询参数：

- `limit`：`int`，可选，默认 `30`。

成功响应 `data`：趋势记录数组（与 `storage.list_score_trend` 一致）。

### 2.6 `POST /api/fetch-leetcode`

请求体字段：

- `url`：`string`，必填，支持 `leetcode.cn` URL 或 slug。
- `refresh`：`bool`，可选。
- `timeout`：`float`，可选，默认 `30`。
- `cache_dir`：`string`，可选。
- `output`：`string`，可选。

成功响应 `data`：归一化题目缓存信息。

### 2.7 `POST /api/prepare-submit`

说明：半自动提交流程的“准备”步骤，只生成待提交代码，不执行提交。

请求体字段：

- `output_dir`：`string`，必填，运行产物目录。
- `url_or_slug`：`string`，可选，覆盖 `run_summary` 中的 slug。
- `lang`：`string`，可选，默认 `python3`。
- `timeout`：`float`，可选。

成功响应 `data`：

- `slug` / `title` / `question_id`
- `function_name`
- `typed_code`（完整提交代码）
- `typed_code_preview`（截断预览）
- `confirm_token`（提交前校验 token）
- `submit_endpoint` / `status_endpoint_template`

### 2.8 `POST /api/submit-leetcode`

说明：半自动提交流程的“真实提交”步骤，必须人工确认后调用。

请求体字段：

- `slug`：`string`，必填。
- `question_id`：`string`，必填。
- `typed_code`：`string`，必填。
- `lang`：`string`，可选，默认 `python3`。
- `confirm_token`：`string`，必填。
- `confirm`：`bool`，必填，必须为 `true`。
- `timeout`：`float`，可选。

成功响应 `data`：

- `submission_id`
- `status_endpoint`
- `submissions_url`
- `raw_response`

### 2.9 `GET /api/submission-status`

查询参数：

- `slug`：`string`，必填。
- `submission_id`：`string`，必填。
- `timeout`：`float`，可选。

成功响应 `data`：

- `state`
- `status_msg`
- `status_runtime`
- `status_memory`
- `compare_result`
- `finished`
- `raw_response`

## 3. 鉴权与安全约束

- 提交相关接口依赖 `.env`：
  - `LMA_LEETCODE_COOKIE`
  - `LMA_LEETCODE_CSRF_TOKEN`（可选）
- 若未显式提供 CSRF token，服务端会尝试从 Cookie 中提取 `csrftoken`。
- `submit-leetcode` 必须通过 `confirm=true` 且 `confirm_token` 校验才能执行，避免误提交。

## 4. 错误语义

- 参数错误或路径不存在：HTTP `400`
- 运行期异常（如 LLM 超时、网络异常、LeetCode 接口错误）：HTTP `500`
- 错误类型来自 Python 异常类名，错误信息来自异常文本。
