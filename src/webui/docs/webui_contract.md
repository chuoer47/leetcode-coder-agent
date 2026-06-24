# Web UI 接口协议（v2 — 旧 Flask API，保留兼容）

> **注意**：当前 Web UI 已迁移到 Streamlit（见 [ARCHITECTURE.md](ARCHITECTURE.md)）。
> 以下 Flask API 保留在 `src/webui/api.py` 和 `src/webui/react_agent_api/` 中，供兼容使用。
> Streamlit 页面直接调用 Python 后端，不经过这些 HTTP API。

## 1. 基本说明

- 协议版本：`v2`
- 服务入口：`webui`（Flask 应用，`src/webui/app.py`）
- 页面入口：
  - `/`：门户页
  - `/multi-agent/`：多 Agent 页面
  - `/react-agent/`：单 Agent 页面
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
    "schema_version": "v2"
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

### 2.3 `POST /api/run-leetcode`

请求体字段：

- `url`：`string`，必填（leetcode.cn URL 或 slug）。
- `refresh`：`bool`，可选。
- `timeout`：`float`，可选，默认 `30`。
- `cache_dir`：`string`，可选。
- `output`：`string`，可选。
- 其余运行参数与 `POST /api/run` 相同。

成功响应 `data`：

```json
{
  "fetch": {
    "slug": "two-sum",
    "normalized_path": "data/multi_agent/leetcode/normalized/two-sum.json"
  },
  "summary": {
    "slug": "two-sum",
    "final_passed": true
  }
}
```

### 2.4 `POST /api/run-all`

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

### 2.5 `GET /api/list-runs?limit=20`

查询参数：

- `limit`：`int`，可选，默认 `20`。

成功响应 `data`：运行记录数组（与 `storage.list_recent_runs` 一致）。

### 2.6 `GET /api/score-trend?limit=30`

查询参数：

- `limit`：`int`，可选，默认 `30`。

成功响应 `data`：趋势记录数组（与 `storage.list_score_trend` 一致）。

### 2.7 `POST /api/fetch-leetcode`

请求体字段：

- `url`：`string`，必填，支持 `leetcode.cn` URL 或 slug。
- `refresh`：`bool`，可选。
- `timeout`：`float`，可选，默认 `30`。
- `cache_dir`：`string`，可选。
- `output`：`string`，可选。

成功响应 `data`：归一化题目缓存信息。

### 2.8 `POST /api/prepare-submit`

说明：提交前的可选步骤，只生成待提交代码，不执行提交。

请求体字段：

- `output_dir`：`string`，必填，运行产物目录。
- `url_or_slug`：`string`，可选，覆盖 `run_summary` 中的 slug。
- `lang`：`string`，可选，默认 `python3`。
- `timeout`：`float`，可选。

成功响应 `data`：

- `slug` / `title` / `question_id`
- `function_name`
- `typed_code`
- `typed_code_preview`
- `submit_endpoint` / `status_endpoint_template`

### 2.9 `POST /api/submit-leetcode`

说明：直接提交代码，无需 `confirm_token` 与人工确认字段。

请求体字段：

- `slug`：`string`，必填。
- `question_id`：`string`，必填。
- `typed_code`：`string`，必填。
- `lang`：`string`，可选，默认 `python3`。
- `timeout`：`float`，可选。

成功响应 `data`：

- `submission_id`
- `status_endpoint`
- `submissions_url`
- `raw_response`

### 2.10 `POST /api/submit-leetcode-auto`

说明：从 `output_dir` 自动准备并提交；可选轮询状态。

请求体字段：

- `output_dir`：`string`，必填。
- `url_or_slug` / `url`：`string`，可选。
- `lang`：`string`，可选，默认 `python3`。
- `timeout`：`float`，可选。
- `wait`：`bool`，可选，默认 `false`。
- `poll_interval`：`float`，可选，默认 `2.0`。
- `max_polls`：`int`，可选，默认 `30`。

成功响应 `data`：

- `prepared`：准备提交结果。
- `submitted`：提交返回结果。
- `status`：轮询开启时返回最终状态（可能为空）。

### 2.11 `GET /api/submission-status`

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
  - `MA_LEETCODE_COOKIE`
  - `MA_LEETCODE_CSRF_TOKEN`（可选）
- 若未显式提供 CSRF token，服务端会尝试从 Cookie 中提取 `csrftoken`。
- 自动提交接口会直接触发真实提交，请确保 Cookie 指向目标账号。

## 4. 错误语义

- 参数错误或路径不存在：HTTP `400`
- 运行期异常（如 LLM 超时、网络异常、LeetCode 接口错误）：HTTP `500`
- 错误类型来自 Python 异常类名，错误信息来自异常文本。
