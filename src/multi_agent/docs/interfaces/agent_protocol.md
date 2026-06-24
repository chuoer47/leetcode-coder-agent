# Agent 协议（v2 — Pydantic 模型驱动）

所有 Agent 输出模型均已迁移到 Pydantic v2 BaseModel，定义在 `src/multi_agent/model/` 下。
协议解析使用 `model_validate()` 替代手写 if-else。
提示词中通过 `{schema}` 占位符自动注入 JSON Schema，LLM 看到完整字段结构。

## 1. Solver 输出（SolutionDraft）

```json
{
  "schema_version": "v1",
  "approach": "哈希表一次遍历",
  "time_complexity": "O(n)",
  "space_complexity": "O(n)",
  "code": "def two_sum(...): ..."
}
```

## 2. Reviewer -> TestAgent 请求（TestGenerationRequest）

```json
{
  "schema_version": "v1",
  "should_generate": true,
  "reason": "基础样例风险较高，触发扩展测试",
  "priority": "high",
  "focus_categories": ["edge", "large", "random", "adversarial"],
  "max_cases": 200,
  "seed": 42,
  "max_generation_seconds": 12.0
}
```

字段说明：

- `should_generate`：是否触发本轮扩展测试。
- `focus_categories`：测试类别建议。
- `max_cases`：测试样例预算上限。

## 3. TestAgent 输出

```json
{
  "schema_version": "v1",
  "test_plan": {
    "problem_slug": "two-sum",
    "categories": ["edge", "large", "random", "adversarial"],
    "seed": 42,
    "max_cases": 200
  },
  "script_path": "outputs/.../gen_tests.py",
  "dataset_path": "outputs/.../generated_tests.jsonl",
  "tests_count": 200,
  "warnings": []
}
```

约束：

1. `gen_tests.py` 必须可执行。
2. 生成结果需可复现（同 seed）。

## 4. Reviewer 复审结果（ReviewResult）

```json
{
  "schema_version": "v1",
  "decision": "accept",
  "next_action": "stop",
  "rationale": "基础和扩展样例均通过",
  "issues": [],
  "improved_code": null,
  "risk_level": "low",
  "risk_score": 10,
  "risk_tags": ["扩展测试通过"]
}
```

## 5. ScoreAgent 输出（ScoreAgentResult）

```json
{
  "schema_version": "v1",
  "confidence": 0.82,
  "source": "mixed",
  "rationale": {
    "efficiency": "约束规模较小，复杂度惩罚降低"
  },
  "scorecard": {
    "correctness": 98,
    "efficiency": 86,
    "robustness": 92,
    "readability": 88,
    "total": 91,
    "mistake_tags": ["无明显缺陷"]
  }
}
```

## 6. NoteWriter 输出（NotePayload）

```json
{
  "schema_version": "v1",
  "template_card": "双指针模板",
  "reflection": "先验证正确性，再优化复杂度",
  "mistake_patterns": ["边界遗漏"],
  "trigger_signals": ["有序数组 + 目标值组合"]
}
```
