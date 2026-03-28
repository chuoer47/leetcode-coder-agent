# baseline 输出截断：重跑指南（一次性）

适用场景：

- `leetcode-ma-bench run-suite` 或 `run-baseline` 中，direct baseline 的 `solution.py` / `baseline_raw_response.txt` 明显被截断（半截代码、缺少结尾、语法不完整）。
- 这种失败会污染对比实验结论，需要用更高的 `max_tokens` 和更长的 API timeout 重新跑 baseline。

本仓库提供一次性脚本：只重跑“发生截断的那几题 baseline”，并将 baseline 的 token / timeout 强制拉高。

## 1. 关键配置（baseline 专用）

这三个环境变量只影响 `leetcode_benchmark` 的 direct baseline：

- `LC_BENCH_BASELINE_API_TIMEOUT_SECONDS`
  - baseline 单次 LLM 请求超时（秒）。
  - 默认：`1800`
- `LC_BENCH_BASELINE_MAX_OUTPUT_TOKENS`
  - baseline 普通文本态 token 上限。
  - 默认：`8192`
- `LC_BENCH_BASELINE_CODE_MAX_OUTPUT_TOKENS`
  - baseline 代码生成态 token 上限。
  - 默认：`32768`

## 2. 一次性脚本

脚本路径：

- `scripts/rerun_truncated_baseline.py`

脚本行为：

- 固定只跑以下 7 题（与“截断清单”保持一致）：
  - `count-fancy-numbers-in-a-range`
  - `count-subarrays-with-k-distinct-integers`
  - `final-element-after-subarray-deletions`
  - `longest-arithmetic-sequence-after-changing-at-most-one-element`
  - `maximum-points-activated-with-one-addition`
  - `minimum-bitwise-or-from-grid`
  - `minimum-operations-to-sort-a-string`
- 强制覆盖 baseline 三个强化配置，并强制 `LC_BENCH_SKIP_EXISTING=0`，避免旧 record 影响本次重跑。
- 逐题真实提交 LeetCode（仍遵循 benchmark 的提交节流）。
- 重跑完成后，会在本次 `experiment_id` 的报告目录中额外写一份 `baseline_rerun_note.json` 作为汇总索引。

运行示例：

```bash
python scripts/rerun_truncated_baseline.py \
  --env-file .env.mini_codex4lc \
  --model qwen3-coder-next:latest
```

产物位置：

- 逐题 record：`data/leetcode_benchmark/reports/<experiment_id>/records/baseline/<slug>.json`
- baseline 汇总：`data/leetcode_benchmark/reports/<experiment_id>/baseline_summary.json`
- 本次脚本额外索引：`data/leetcode_benchmark/reports/<experiment_id>/baseline_rerun_note.json`
- baseline 输出：`outputs/leetcode_benchmark/baseline/<slug>/<run_id>/`

