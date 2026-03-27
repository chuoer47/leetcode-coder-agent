示例（仅示意结构）：

```json
{
  "schema_version": "v2",
  "action_type": "tool_call",
  "thought": "先把候选代码写入 workspace。写文件时优先把完整代码放进 tool_arguments.content。",
  "tool_name": "workspace_write_solution",
  "tool_arguments": {
    "content": "def solve(x):\n    return x\n"
  }
}
```

```json
{
  "schema_version": "v2",
  "action_type": "tool_call",
  "thought": "先运行本地验证，确认当前实现是否通过样例。",
  "tool_name": "workspace_run_solution_tests",
  "tool_arguments": {}
}
```

```json
{
  "schema_version": "v2",
  "action_type": "tool_call",
  "thought": "本地通过，继续在线提交拿真实评测结果。",
  "tool_name": "workspace_leetcode_submit",
  "tool_arguments": {
    "wait": true,
    "max_polls": 20,
    "poll_interval_seconds": 2.0
  }
}
```

```json
{
  "schema_version": "v2",
  "action_type": "final_answer",
  "thought": "本地与在线结果均通过，结束任务。",
  "approach": "哈希表一次遍历",
  "time_complexity": "O(n)",
  "space_complexity": "O(n)"
}
```
