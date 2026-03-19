from __future__ import annotations

import argparse
from pathlib import Path

from .config import load_settings
from .suite import BenchmarkSuiteRunner


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="LeetCode baseline/agent 实验命令行")
    parser.add_argument("--env-file", type=Path, default=None, help="默认复用 .env.mini_codex4lc")
    sub = parser.add_subparsers(dest="command", required=True)

    probe_parser = sub.add_parser("probe-submit", help="先做一次真实提交探针")
    probe_parser.add_argument("--problem", required=True, type=Path)
    probe_parser.add_argument("--mode", choices=["baseline", "agent"], default="baseline")
    probe_parser.add_argument("--backend", choices=["openai"], default=None)
    probe_parser.add_argument("--model", default=None)
    probe_parser.add_argument("--experiment-id", default=None)

    base_parser = sub.add_parser("run-baseline", help="批量执行 baseline 并真实提交")
    base_parser.add_argument("--problems-dir", type=Path, default=Path("data/test"))
    base_parser.add_argument("--backend", choices=["openai"], default=None)
    base_parser.add_argument("--model", default=None)
    base_parser.add_argument("--experiment-id", default=None)

    agent_parser = sub.add_parser("run-agent", help="批量执行 agent 并真实提交")
    agent_parser.add_argument("--problems-dir", type=Path, default=Path("data/test"))
    agent_parser.add_argument("--backend", choices=["openai"], default=None)
    agent_parser.add_argument("--model", default=None)
    agent_parser.add_argument("--experiment-id", default=None)

    suite_parser = sub.add_parser("run-suite", help="探针 + baseline + agent + 报告")
    suite_parser.add_argument("--problems-dir", type=Path, default=Path("data/test"))
    suite_parser.add_argument("--probe-problem", type=Path, default=Path("examples/problems/two_sum.json"))
    suite_parser.add_argument("--backend", choices=["openai"], default=None)
    suite_parser.add_argument("--model", default=None)
    suite_parser.add_argument("--experiment-id", default=None)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    settings = load_settings(env_file=args.env_file, backend_override=getattr(args, "backend", None), model_override=getattr(args, "model", None))
    runner = BenchmarkSuiteRunner(settings=settings)

    if args.command == "probe-submit":
        record = runner.run_probe(problem_path=args.problem, mode=args.mode, experiment_id=args.experiment_id)
        print(f"[PROBE] mode={args.mode} slug={record.slug} accepted={record.online_submission.accepted} status={record.online_submission.status_msg} output={record.output_dir}")
        raise SystemExit(0 if record.online_submission.accepted else 1)

    if args.command == "run-baseline":
        records = runner.run_baseline_batch(problems_dir=args.problems_dir, experiment_id=args.experiment_id)
        accepted = sum(1 for item in records if item.online_submission.accepted)
        print(f"[BASELINE] total={len(records)} accepted={accepted}")
        raise SystemExit(0)

    if args.command == "run-agent":
        records = runner.run_agent_batch(problems_dir=args.problems_dir, experiment_id=args.experiment_id)
        accepted = sum(1 for item in records if item.online_submission.accepted)
        print(f"[AGENT] total={len(records)} accepted={accepted}")
        raise SystemExit(0)

    if args.command == "run-suite":
        report_path = runner.run_suite(problems_dir=args.problems_dir, probe_problem=args.probe_problem, experiment_id=args.experiment_id)
        print(f"[SUITE] report={report_path}")
        raise SystemExit(0)

    parser.print_help()
    raise SystemExit(1)
