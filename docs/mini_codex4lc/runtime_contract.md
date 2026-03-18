# mini_codex4lc 运行接口契约（v2）

## 1. 输入

命令：

```bash
leetcode-ma-mini run --problem <problem_json_path> [--backend openai] [--model <id>] [--env-file <path>]
```

题目文件需满足 `Problem` 结构（与 `leetcode_multi_agent` 保持一致）：

- `slug`
- `title`
- `description`
- `function_name`
- `signature`
- `constraints`
- `tests`

## 2. 运行流程

1. `load_problem`
2. （可选）`retrieve_memories`
3. Planner 生成 `PlanResult`
4. ReAct 循环：
   - 产出 `tool_call` 或 `final_answer`
   - `tool_call` 走 `ToolExecutionService.invoke`
   - 记录 `ReactTraceEntry`
5. 若无 `final_answer`，尝试回退 `candidate_code`
6. 执行最终 `run_solution_tests`
7. 落盘产物并输出 `SingleRunSummary`

## 3. ReAct 工具调用约束

当前允许工具：

- `run_solution_tests`
- `retrieve_memories`

不在白名单内的工具会被拒绝，并记入 trace（`status=error`，`error_type=ToolNotAllowed`）。

## 4. 协议版本

- prompt payload / run summary 使用 `schema_version=v2`
- 解析器兼容 `v1` 与 `v2` 输入（便于迁移）

## 5. 关键数据结构

- `PlanResult`
  - `objective`
  - `done_definition`
  - `steps[]`
- `ActionDecision`
  - `action_type`
  - `thought`
  - `tool_name/tool_arguments`（当 `tool_call`）
  - `final_code`（当 `final_answer`）
- `ReactTraceEntry`
  - `turn_index`
  - `action_type`
  - `tool_name`
  - `observation_summary`
  - `status`
- `SingleRunSummary`
  - `final_passed`
  - `final_pass_count/total_tests`
  - `steps_taken/tool_calls/tool_errors`
  - `stopped_reason`

## 6. 停止条件

- `final_answer`：正常结束
- `max_steps_reached`：达到最大轮次
- `max_tool_errors_exceeded`：工具错误次数超阈值
- `fallback_candidate_code`：无 final_answer，但存在 candidate_code

## 7. 环境变量

推荐命名空间（独立）：

- `MC4LC_BACKEND`
- `MC4LC_MODEL`
- `MC4LC_API_KEY`
- `MC4LC_BASE_URL`
- `MC4LC_PROMPT_PROFILE`
- `MC4LC_PROMPT_CONFIG_PATH`
- `MC4LC_MAX_STEPS`
- `MC4LC_MAX_TOOL_ERRORS`
- `MC4LC_OBSERVATION_WINDOW`
- `MC4LC_OBSERVATION_PREVIEW_CHARS`
- `MC4LC_ENABLE_MEMORY_RETRIEVAL`
- `MC4LC_MEMORY_TOP_K`
- `MC4LC_DATA_DIR` / `MC4LC_OUTPUTS_DIR` / `MC4LC_DB_PATH`
- `MC4LC_LOG_*`
- `MC4LC_SANDBOX_*`

兼容回退：

- 若未配置 `MC4LC_*`，仍会回退读取 `LMA_MINI_CODEX4LC_*` 与 `LLM_*`。

环境文件加载优先级：

1. CLI `--env-file`
2. `MC4LC_ENV_FILE`
3. 当前目录 `.env.mini_codex4lc`
4. 当前目录 `.env`

## 8. Debug 回溯约定

- 当使用 `leetcode-ma-mini ... --debug`：
  - 日志级别切为 `DEBUG`
  - LLM 输入/输出记录模式切为 `preview`
  - 日志事件附带 `debug_tag`：
    - `mini_codex4lc.debug.llm`
    - `mini_codex4lc.debug.planner`
    - `mini_codex4lc.debug.react`

## 9. 代码文本归一化约定

- ReAct 协议解析阶段会对 `candidate_code/final_code` 做轻量归一化：
  - 处理模型返回的“二次字符串包裹”
  - 处理单行 `\\n` 双重转义代码并还原为真实换行
- 目标：避免 `solution.py` 出现字面量转义序列导致不可读/不可执行。
