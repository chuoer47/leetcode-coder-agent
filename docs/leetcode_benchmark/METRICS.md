# leetcode_benchmark 指标说明

本文档说明 `leetcode_benchmark` 当前会自动记录哪些指标，以及这些指标的口径。

## 1. 主对比指标

这些指标建议直接用于 baseline vs agent 对比。

### 1.1 在线结果

- `online_submission.accepted`
  - 是否最终 `AC`。
  - `true` 表示 LeetCode 在线通过。
- `online_submission.status_msg`
  - 在线状态文本。
  - 例如 `Accepted`、`Wrong Answer`、`Runtime Error`。
- `online_submission.compare_result`
  - LeetCode 返回的对拍比例。
  - `100.00%` 通常等价于完全通过。

### 1.2 本地结果

- `local_eval.total_tests`
  - 本地测试总数。
  - 注：当前来自题面样例与运行时最终本地评测。
- `local_eval.passed_tests`
  - 本地通过数。
- `local_eval.failed_tests`
  - 本地失败数。
- `local_eval.pass_ratio`
  - 本地通过率，范围 `0~1`。
- `local_eval.all_passed`
  - 本地是否全过。

### 1.3 时间与成本

- `wall_clock_ms`
  - 求解阶段耗时。
  - 不包含人为加入的提交节流等待。
- `llm_metrics.calls`
  - LLM 调用次数。
- `llm_metrics.total_duration_ms`
  - LLM 总耗时。
- `llm_metrics.prompt_tokens`
  - 输入 token 数总和；若后端未返回则为 `null`。
- `llm_metrics.completion_tokens`
  - 输出 token 数总和；若后端未返回则为 `null`。
- `llm_metrics.total_tokens`
  - 总 token 数；若后端未返回则为 `null`。

## 2. 在线提交过程指标

- `online_submission.prepared`
  - 是否成功完成 `prepare_submission`。
- `online_submission.attempted`
  - 是否真正发起了提交请求。
- `online_submission.waited_seconds`
  - 提交前因节流实际等待的秒数。
- `online_submission.submission_id`
  - LeetCode 提交 ID。
- `online_submission.poll_count`
  - 状态轮询次数。
- `online_submission.finished`
  - 是否在当前轮询窗口内拿到最终状态。
- `online_submission.state`
  - LeetCode 内部状态字段。
- `online_submission.status_runtime`
  - LeetCode 返回的运行时文本，例如 `1 ms`。
- `online_submission.status_memory`
  - LeetCode 返回的内存文本，例如 `10 MB`。

## 3. Agent 专属过程指标

只有 `mode=agent` 时才会写入。

- `agent_metrics.steps_taken`
  - `react_trace` 总步数。
- `agent_metrics.tool_calls`
  - 工具调用总次数。
- `agent_metrics.tool_errors`
  - 工具错误总次数。
- `agent_metrics.stopped_reason`
  - ReAct loop 停止原因（历史状态机版本也复用该字段）。
- `agent_metrics.base_repairs_used`
  - 状态机版本遗留字段；当前 `mini_codex4lc` 单 loop 版本通常为 `0`。
- `agent_metrics.duel_repairs_used`
  - 状态机版本遗留字段；当前 `mini_codex4lc` 单 loop 版本通常为 `0`。
- `agent_metrics.duel_cases_count`
  - 对拍样例数。
- `agent_metrics.duel_mismatch_total`
  - 对拍不一致样例数。
- `agent_metrics.memory_hits`
  - RAG / 记忆检索命中条数。
- `agent_metrics.template_read_calls`
  - `shell_read_file` 读取模板次数。
- `agent_metrics.template_search_calls`
  - `shell_search_text` 搜索模板次数。
- `agent_metrics.state_done_count`
  - 状态机版本遗留字段；当前 `mini_codex4lc` 单 loop 版本通常为 `0`。
- `agent_metrics.tool_call_successes`
  - 成功工具调用数。
- `agent_metrics.tool_call_failures`
  - 失败工具调用数。

## 4. Baseline 专属指标

- `baseline_notes.used_placeholder`
  - 当 direct baseline 没有给出可直接提交的有效入口时，会自动补一个占位实现以保证可提交。
  - `true` 表示本题结果带有兜底占位函数。
- `baseline_notes.raw_response_chars`
  - baseline 原始模型输出字符数。

## 5. 错误字段

- `error_type`
  - 运行主链路级错误类型。
- `error_message`
  - 运行主链路级错误信息。
- `online_submission.prepare_error_type`
  - 提交准备阶段异常类型。
- `online_submission.submit_error_type`
  - 提交阶段异常类型。
- `online_submission.poll_error_type`
  - 轮询阶段异常类型。

## 6. 汇总报告口径

生成报告时，会自动输出：

- baseline 汇总
- agent 汇总
- 共同题目的配对对比
- `仅 Agent AC` / `仅 Baseline AC` / `双方都 AC` / `双方都未 AC`
- 逐题对比表

说明：

- 当前 `avg_total_tokens` 只有在 OpenAI/Ollama 兼容接口返回 usage 时才有值。
- `wall_clock_ms` 用于衡量解题求解成本，不把提交节流等待计入其中，避免等待时间淹没模型与 agent 的真实差异。
