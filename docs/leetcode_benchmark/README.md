# leetcode_benchmark 文档索引

本目录对应 `src/leetcode_benchmark/`，负责：

- 构建 direct baseline 与 `mini_codex4lc` agent 的统一实验流水线。
- 统一做 LeetCode 自动提交、节流等待、状态轮询。
- 统一沉淀实验指标、逐题记录和最终对比报告。

## 1. 目录内容

- `CLI.md`
  - 命令入口、典型命令、输出目录说明。
- `METRICS.md`
  - 全量指标字段说明。
  - baseline / agent 共用指标与 agent 专属指标的口径。
- `RERUN_TRUNCATED_BASELINE.md`
  - baseline 输出截断时的“一次性重跑”指南与脚本说明。

## 2. 关键代码

- `src/leetcode_benchmark/config.py`
  - 实验层配置加载。
- `src/leetcode_benchmark/baseline_runner.py`
  - one-shot baseline 直接解题与本地评测。
- `src/leetcode_benchmark/submission.py`
  - 提交节流、随机抖动、状态轮询。
- `src/leetcode_benchmark/metrics.py`
  - 从运行产物与日志中提取统一指标。
- `src/leetcode_benchmark/report.py`
  - 汇总统计与 Markdown 报告生成。
- `src/leetcode_benchmark/suite.py`
  - baseline / agent / probe / suite 总编排。
- `src/leetcode_benchmark/cli.py`
  - 独立实验 CLI。
- `src/leetcode_benchmark/model/`
  - 实验记录、在线提交、LLM 指标等 dataclass 模型。

## 3. 设计边界

- `mini_codex4lc`
  - 只负责单题求解。
  - 不负责批量实验、报告汇总、baseline 管理。
- `leetcode_benchmark`
  - 不关心状态机细节。
  - 只消费 `mini_codex4lc` 的运行产物，并补上提交与指标层。
- `leetcode_core`
  - 继续负责 LeetCode 拉题与提交 API 细节。
  - `leetcode_benchmark` 不重复实现提交 HTTP 逻辑。

## 4. 产物位置

- 单题 baseline 输出：`outputs/leetcode_benchmark/baseline/<slug>/<run_id>/`
- 单题 agent 输出：沿用 `outputs/mini_codex4lc/<slug>/<run_id>/`
- 实验记录：`data/leetcode_benchmark/reports/<experiment_id>/records/<mode>/<slug>.json`
- 汇总报告：`data/leetcode_benchmark/reports/<experiment_id>/comparison_report.md`
- 事件库：`data/leetcode_benchmark/logs/events.db`

## 5. baseline 强化配置

为避免本地 `Ollama + qwen3-coder-next` 在重题上出现“代码输出被截断”或“请求超时过短”的问题，`leetcode_benchmark` 为 direct baseline 提供了独立强化参数：

- `LC_BENCH_BASELINE_API_TIMEOUT_SECONDS`
  - baseline 单次 LLM 请求超时。
  - 默认：`1800`
- `LC_BENCH_BASELINE_MAX_OUTPUT_TOKENS`
  - baseline 普通文本态输出上限。
  - 默认：`8192`
- `LC_BENCH_BASELINE_CODE_MAX_OUTPUT_TOKENS`
  - baseline 代码生成态输出上限。
  - 默认：`32768`

这些参数只影响 `leetcode_benchmark` 的 direct baseline，不改变 `mini_codex4lc` agent 的默认运行参数。
