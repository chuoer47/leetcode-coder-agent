# Runner 协议（v1）

## 1. 代码执行 Runner

输入：

```json
{
  "code": "def foo(...): ...",
  "function_name": "foo",
  "tests": [{"input": {}, "expected": 1, "unordered": false}]
}
```

执行说明：

1. 当前版本通过统一沙盒入口执行，默认支持 `auto/process/nsjail`。
2. 推荐生产使用 `nsjail`，并开启禁网与资源限制。
3. 运行错误统一记录 `runtime_error_type`（`sandbox_config/timeout/runtime`）。

输出：

```json
{
  "runtime_error": "",
  "runtime_error_type": "",
  "elapsed_ms": 12.5,
  "total": 10,
  "passed_count": 9,
  "failed_count": 1,
  "pass_ratio": 0.9,
  "all_passed": false,
  "results": [
    {"index": 0, "passed": true, "input": {}, "expected": 1, "actual": 1, "error": ""}
  ]
}
```

## 2. 测试生成脚本 Runner

约定：

- 脚本 stdout 必须输出 JSON。
- 支持两种格式：
  1. `list[case]`
  2. `{ "tests": list[case] }`

每个 `case` 必须包含：

- `input`
- `expected`
- 可选 `unordered`

错误处理：

1. 超时 -> 抛出错误并终止本次运行。
2. 输出非 JSON -> 抛出错误并终止本次运行。
3. 无有效样例 -> 抛出错误并终止本次运行。

沙盒行为详见：`sandbox_contract.md`

## 3. 对拍 Runner（`run_duel`）

输入：

```json
{
  "candidate_code": "def solve(...): ...",
  "oracle_code": "def solve(...): ...",
  "function_name": "solve",
  "cases": [{"input": {"x": 1}}],
  "top_k": 5
}
```

输出（摘要）：

```json
{
  "total": 100,
  "passed": 93,
  "failed": 7,
  "pass_ratio": 0.93,
  "elapsed_ms": 81.4,
  "all_passed": false,
  "mismatch_total": 7,
  "mismatches": [
    {
      "index": 12,
      "input": {"x": 10},
      "error_type": "output_mismatch",
      "message": "candidate output is different from oracle output"
    }
  ],
  "runtime_error": "",
  "runtime_error_type": ""
}
```

说明：

1. `mismatches` 仅返回 `top_k` 条，避免上下文膨胀。
2. 若编译错误、沙盒错误或超时，`runtime_error_type` 分别为 `runtime/sandbox_config/timeout`。
