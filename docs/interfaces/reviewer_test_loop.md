# Reviewer/TestAgent 闭环（v1）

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

## 降级策略

1. Reviewer 请求失败 -> 回退 stub Reviewer。
2. TestAgent 失败 -> 回退 stub TestAgent。
3. 扩展数据为空 -> 回退原始题目样例，保证流程不终止。
