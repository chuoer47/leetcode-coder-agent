# 评分协议（v1）

## 评分输入上下文

1. 题目上下文：约束、描述、基础样例。
2. 代码上下文：复杂度声明、代码长度、可读性提示。
3. 执行上下文：
   - 基础通过率
   - 扩展通过率
   - 运行耗时
   - 扩展轮次摘要（每轮仅传：
     - `generated_tests_count`
     - `run_result` 统计
     - `run_result.failed_samples` top-k 摘要）
4. 风险上下文：Reviewer 风险分与问题标签。

当前实现中，Orchestrator 通过强类型对象 `ScoreAgentContext`（Pydantic BaseModel）传递上述信息，不直接传裸 `dict`。

`ScoreCard` 模型使用 Pydantic 验证器，分数自动 clamp 到 0-100 范围。

说明：

1. 出于上下文预算控制，评分阶段不再传递 `test_rounds` 的全量测试明细与全量执行结果。
2. 大样例仍参与执行，但在评分输入中仅保留摘要字段。

## 评分组成

### 1) 规则评分（Rule Score）

输出 `rule_scorecard` 与 `rule_vote`，稳定可解释。

### 2) ScoreAgent 评分

输出 `score_agent.scorecard` 与 `confidence`。

### 3) 融合评分

- 公式：`final = alpha * rule + (1-alpha) * agent`
- 参数：
  - `alpha = MA_SCORE_FUSION_ALPHA`
  - `confidence_threshold = MA_SCORE_CONFIDENCE_THRESHOLD`
- 回退：当 `confidence < threshold` 时，直接使用规则分。

## 投票权重（v1）

- 正确性：40%
- 复杂度：20%
- 风险：20%
- 简洁度：10%
- 稳定性：10%

Tie-Break：

1. 通过样例数
2. 效率分
3. 代码长度（越短越优）
