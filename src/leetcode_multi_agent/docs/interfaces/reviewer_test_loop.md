# Reviewer/TestAgent 闭环（v2）

## 状态机

1. `REVIEW_INITIAL`：Reviewer 基于基础样例给出风险。
2. `REQUEST_TEST`：Reviewer 生成 `test_request`。
3. `GENERATE_TESTS`：TestAgent 生成脚本与扩展数据。
4. `RUN_EXT_TESTS`：运行扩展测试。
5. `REVIEW_REASSESS`：Reviewer 复审。
6. `LOOP_CHECK`：若 `next_action=retest` 且未超轮次，继续下一轮。
7. `STOP`：闭环结束。

## 轮次与预算

- 最大轮次：`LMA_MAX_TEST_ROUNDS`（默认 2）
- 每轮样例预算：`LMA_GENERATED_TEST_MAX_CASES`
- 脚本执行超时：`LMA_GENERATED_TEST_TIMEOUT_SECONDS`
- 复审摘要 top-k：`LMA_REASSESS_FAILED_TOP_K`
- 字段预览截断：`LMA_REASSESS_VALUE_PREVIEW_CHARS`

## Reassess 上下文策略（v1）

为避免超大样例导致 LLM 上下文膨胀，`Reviewer.reassess` 阶段不再注入 `ext_run.results` 全量数据。

改为注入以下摘要：

1. 扩展测试统计：`total/passed_count/failed_count/pass_ratio/elapsed_ms`
2. 失败样例摘要（top-k）：
- `index`
- `error_type`
- `message`
- `input_summary/expected_summary/actual_summary`

说明：

1. 大样例仍会参与执行评测，不影响执行覆盖面。
2. 仅评审上下文做压缩，避免超时。
3. 摘要压缩采用轻量 AOP 拦截层（装饰器）完成，不改动主流程编排逻辑。

## 异常策略

1. Reviewer 请求失败 -> 直接抛错并终止本次运行。
2. TestAgent 生成脚本失败 -> 记录 warning，写入降级轮次结果，结束扩展测试闭环但继续后续流程（评分/落盘/复盘）。
3. 扩展数据为空 -> 记录 warning，按降级轮次处理并继续主流程。

### 降级轮次结果约定

当测试生成失败时，轮次结果会写入：

1. `bundle.test_plan.enabled=false`
2. `bundle.test_plan.reason=test_generation_failed`
3. `run_result.runtime_error_type=test_generation_failed`
4. `run_result.runtime_error=<error_message>`
