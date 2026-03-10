# 运行报告

## 验证环境

- 日期：2026-03-11
- Python：3.13.3
- 虚拟环境：`.venv_stage2`
- 安装命令：`python -m pip install -e '.[dev]'`

## 一、测试验证

执行：

```bash
python -m pytest -q
```

结果：

- `4 passed`

## 二、第二阶段能力验证（stub）

执行：

```bash
python -m leetcode_multi_agent.cli run-all --problems-dir examples/problems --backend stub
```

结果：

- `binary-search`：`4/4`，winner=`solver-baseline`，vote=`95.85`
- `two-sum`：`4/4`，winner=`solver-baseline`，vote=`94.2`
- `valid-parentheses`：`5/5`，winner=`solver-baseline`，vote=`94.2`
- 总失败题数：`0`

验证点：

- 并行多 Solver 生效（`baseline/optimized/conservative` 均有候选记录）。
- 投票选优生效（复杂度较低方案稳定获胜）。
- 产物中含候选对比与投票细节。

示例产物目录：

- `outputs/two-sum/20260311_001659_two-sum/`
- `outputs/two-sum/20260311_001659_two-sum/candidates/solver-baseline/`
- `outputs/two-sum/20260311_001659_two-sum/candidates/solver-conservative/`

## 三、RAG 记忆检索验证

观察点：

- 在后续题目运行中，`run_summary.json` 的 `retrieved_memories` 非空。
- 检索结果包含历史模板卡片、反思、错误模式与触发信号。

示例：

- `outputs/two-sum/20260311_001659_two-sum/run_summary.json`
- 其中 `retrieved_memories` 命中历史 `binary-search` 记忆条目。

## 四、复盘评分趋势验证

执行：

```bash
python -m leetcode_multi_agent.cli score-trend --limit 10
```

结果示例：

- `binary-search`：score=`96.06` vote=`95.85`
- `two-sum`：score=`94.0` vote=`94.2`
- `valid-parentheses`：score=`94.0` vote=`94.2`

说明：

- 趋势数据来自 `scorecards` 表（仅统计获胜候选）。

## 五、OpenAI 兼容链路验证（Qwen）

执行：

```bash
LMA_API_TIMEOUT_SECONDS=20 LMA_API_MAX_RETRIES=0 \
python -m leetcode_multi_agent.cli run \
  --problem examples/problems/valid_parentheses.json \
  --backend openai \
  --profiles baseline
```

结果：

- `valid-parentheses`：`5/5`
- winner=`solver-baseline`
- 输出目录：`outputs/valid-parentheses/20260311_001752_valid-parentheses/`

补充说明：

- 本次运行中，`Solver/Reviewer` 出现超时并自动回退到 `stub`，流程仍完整结束。
- 回退信息已记录在该次 `run_summary.json` 的 `candidates[].warnings`。
