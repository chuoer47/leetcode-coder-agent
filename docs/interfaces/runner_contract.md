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

输出：

```json
{
  "runtime_error": "",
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
