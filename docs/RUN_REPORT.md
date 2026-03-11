# 运行报告

## 验证环境

- 日期：2026-03-11
- Python：3.13.2
- Conda 环境：`leetcode-ma`（base：`/home/amax01/miniconda3/bin/python`）
- 安装命令：`python -m pip install -e '.[dev]'`

## 1) 单元测试

执行：

```bash
python -m pytest -q
```

结果：

- `5 passed`

## 2) Reviewer/TestAgent 闭环（stub）

执行：

```bash
python -m leetcode_multi_agent.cli run-all --problems-dir examples/problems --backend stub
```

结果：

- `binary-search`: `4/4`
- `two-sum`: `4/4`
- `valid-parentheses`: `5/5`
- 总失败：`0`

说明：

- 候选目录中可见 `test_rounds.json`。
- 生成脚本与数据文件可在 `candidates/<solver_id>/test_round_*/` 找到。

## 3) ScoreAgent 融合评分

验证点：

- `score_rule.json`：规则分
- `score_agent.json`：评分 Agent 输出
- `scorecard.json`：融合后的最终分

示例目录：

- `outputs/two-sum/20260311_124101_442443_two-sum/`

## 4) 协议版本与串行调用模式

验证点：

- `run_summary.json` 包含：
  - `schema_version: v1`
  - `llm_call_mode: serial`

## 5) OpenAI 兼容链路（Qwen）

执行：

```bash
LMA_API_TIMEOUT_SECONDS=20 LMA_API_MAX_RETRIES=0 \
python -m leetcode_multi_agent.cli run \
  --problem examples/problems/valid_parentheses.json \
  --backend openai \
  --profiles baseline \
  --max-test-rounds 1
```

结果：

- `valid-parentheses`: `5/5`
- winner=`solver-baseline`
- 输出目录：`outputs/valid-parentheses/20260311_124152_115192_valid-parentheses/`

说明：

- 在超时场景下，系统会自动回退 stub 并继续完成。
- 回退信息写入 `run_summary.json -> candidates[].warnings`。

## 6) 日志链路验证

执行：

```bash
python -m leetcode_multi_agent.cli run \
  --problem examples/problems/binary_search.json \
  --backend stub \
  --profiles baseline \
  --max-test-rounds 1 \
  --debug
```

验证点：

- 控制台可见阶段事件：`run.start -> candidate.start -> agent.* -> run.end`。
- 输出目录存在：`logs/run.jsonl`。
- `run.jsonl` 至少包含：
  - `run.start`
  - `run.end`
  - `fallback.stub.used`（仅当出现回退时）
