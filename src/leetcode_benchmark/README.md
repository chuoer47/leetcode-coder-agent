# leetcode_benchmark 📊

`leetcode_benchmark` 负责把“题目 -> 运行 -> 提交 -> 指标 -> 报告”串成统一实验流水线。

它主要用于比较：

- direct baseline
- `mini_codex4lc` 单 ReAct Agent

## 这个项目负责什么

- 统一 baseline 与 agent 的单题、批量实验入口。
- 统一 LeetCode 在线提交、轮询状态、节流等待与随机抖动。
- 抽取本地评测、在线评测、LLM 调用、工具使用等指标。
- 生成逐题记录与最终对比报告。

## 命令入口

- `leetcode-ma-bench probe-submit`
- `leetcode-ma-bench run-baseline`
- `leetcode-ma-bench run-agent`
- `leetcode-ma-bench run-suite`

## 输出位置

- baseline 运行产物：`outputs/leetcode_benchmark/baseline/<slug>/<run_id>/`
- agent 运行产物：`outputs/mini_codex4lc/<slug>/<run_id>/`
- 实验记录：`data/leetcode_benchmark/reports/<experiment_id>/records/`
- 汇总报告：`data/leetcode_benchmark/reports/<experiment_id>/comparison_report.md`

## 文档导航

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
  - 说明实验流水线、指标生成和报告链路。
- [docs/CLI.md](docs/CLI.md)
  - 命令与典型用法。
- [docs/METRICS.md](docs/METRICS.md)
  - 指标口径与字段说明。
- [docs/RERUN_TRUNCATED_BASELINE.md](docs/RERUN_TRUNCATED_BASELINE.md)
  - baseline 输出被截断时的补跑指南。

## 关键代码

- [suite.py](suite.py)
- [baseline_runner.py](baseline_runner.py)
- [submission.py](submission.py)
- [metrics.py](metrics.py)
- [report.py](report.py)
- [cli.py](cli.py)

## 测试

- `tests/leetcode_benchmark/`

这个项目不负责题解策略本身，只负责把已有求解链路放到统一实验框架里进行记录与比较。
