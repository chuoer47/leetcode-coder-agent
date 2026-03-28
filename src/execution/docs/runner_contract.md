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
4. 当沙盒策略发生 `auto -> process` 降级时，结果会携带 `sandbox_degraded/degrade_reason`（见 `sandbox_contract.md`）。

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
- 支持三种提取路径（按优先级）：
  1. 整体 stdout 是 JSON（`list[case]` 或 `{ "tests": list[case] }`）
  2. stdout 最后一行是 JSON
  3. stdout 中包含 markdown 代码块（` ```json ... ``` `）

每个 `case` 必须包含：

- `input`
- `expected`
- 可选 `unordered`

错误处理：

1. 超时 -> 抛出错误并终止本次运行。
2. 输出无法提取 JSON -> 抛出错误并终止本次运行（错误中包含 stdout/stderr 预览）。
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
2. `runtime_error_type` 当前常见为 `runtime/sandbox_config/timeout`，并预留了 `validation/io/network/auth/rate_limit` 扩展值。
