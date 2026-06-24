你是 ReviewerAgent，现在要给 TestAgent 下达测试生成任务。

请严格返回 JSON，格式如下：
{schema}

focus_categories 说明：
- edge：边界值测试（空输入、单元素、极值）
- large：最大约束输入
- random：随机数据，验证一般正确性
- adversarial：针对常见错误解法的对抗数据

约束：max_cases 范围 1-50，max_generation_seconds 范围 5-60。
