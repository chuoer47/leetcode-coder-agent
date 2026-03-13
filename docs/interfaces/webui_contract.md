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

成功响应 `data`：

```json
{
  "slug": "string-to-integer-atoi",
  "title": "字符串转换整数 (atoi)",
  "tests_count": 5,
  "cache_hit": false,
  "raw_path": "data/leetcode/raw/string-to-integer-atoi.raw.json",
  "normalized_path": "data/leetcode/normalized/string-to-integer-atoi.json"
}
```

## 3. 错误语义

- 参数错误或路径不存在：HTTP `400`
- 运行期异常（如 LLM 超时、网络异常）：HTTP `500`
- 错误类型来自 Python 异常类名，错误信息来自异常文本。
