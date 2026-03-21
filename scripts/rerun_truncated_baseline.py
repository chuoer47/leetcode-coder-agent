#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile
from dataclasses import asdict
from datetime import datetime
from pathlib import Path


TRUNCATED_SLUGS = [
    "count-fancy-numbers-in-a-range",
    "count-subarrays-with-k-distinct-integers",
    "final-element-after-subarray-deletions",
    "longest-arithmetic-sequence-after-changing-at-most-one-element",
    "maximum-points-activated-with-one-addition",
    "minimum-bitwise-or-from-grid",
    "minimum-operations-to-sort-a-string",
]


def _ensure_repo_src_on_path() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    src_dir = repo_root / "src"
    if str(src_dir) not in sys.path:
        sys.path.insert(0, str(src_dir))


def _now_stamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def _symlink_or_copy(src: Path, dst: Path) -> None:
    try:
        os.symlink(src.resolve(), dst)
    except Exception:
        shutil.copy2(src, dst)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="一次性重跑：仅 baseline（修复输出截断用）")
    parser.add_argument("--env-file", type=Path, default=Path(".env.mini_codex4lc"), help="运行环境文件")
    parser.add_argument("--problems-dir", type=Path, default=Path("data/test"), help="题目 JSON 目录（默认 data/test）")
    parser.add_argument("--backend", choices=["openai"], default=None, help="可选覆盖 backend（默认走 env）")
    parser.add_argument("--model", default=None, help="可选覆盖 model（默认走 env）")
    parser.add_argument("--experiment-id", default=None, help="可选指定 experiment_id")

    parser.add_argument("--baseline-api-timeout-seconds", type=float, default=1800.0, help="baseline 单次 LLM 请求超时")
    parser.add_argument("--baseline-max-output-tokens", type=int, default=8192, help="baseline 普通文本态 token 上限")
    parser.add_argument("--baseline-code-max-output-tokens", type=int, default=32768, help="baseline 代码态 token 上限")
    return parser


def main() -> int:
    _ensure_repo_src_on_path()
    args = build_parser().parse_args()

    env_file = args.env_file if args.env_file and args.env_file.exists() else None
    problems_dir = args.problems_dir
    if not problems_dir.exists():
        print(f"[ERROR] problems_dir 不存在: {problems_dir}", file=sys.stderr)
        return 2

    missing: list[str] = []
    problem_files: list[Path] = []
    for slug in TRUNCATED_SLUGS:
        path = problems_dir / f"{slug}.json"
        if not path.exists():
            missing.append(str(path))
        else:
            problem_files.append(path)
    if missing:
        print("[ERROR] 缺少题目文件：", file=sys.stderr)
        for item in missing:
            print(f"  - {item}", file=sys.stderr)
        return 2

    # 强制覆盖 baseline 相关配置，避免 env_file 中的旧值影响本次重跑。
    os.environ["LC_BENCH_BASELINE_API_TIMEOUT_SECONDS"] = str(args.baseline_api_timeout_seconds)
    os.environ["LC_BENCH_BASELINE_MAX_OUTPUT_TOKENS"] = str(args.baseline_max_output_tokens)
    os.environ["LC_BENCH_BASELINE_CODE_MAX_OUTPUT_TOKENS"] = str(args.baseline_code_max_output_tokens)
    # 即便 record 已存在也强制重跑（本脚本通常用于修复一次脏结果）。
    os.environ["LC_BENCH_SKIP_EXISTING"] = "0"

    experiment_id = args.experiment_id or f"baseline_rerun_truncated_{_now_stamp()}"

    from leetcode_benchmark.config import load_settings
    from leetcode_benchmark.suite import BenchmarkSuiteRunner
    from leetcode_benchmark.utils import write_json

    with tempfile.TemporaryDirectory(prefix="leetcode_ma_baseline_rerun_") as tmp:
        tmp_dir = Path(tmp)
        for path in problem_files:
            _symlink_or_copy(path, tmp_dir / path.name)

        settings = load_settings(env_file=env_file, backend_override=args.backend, model_override=args.model)
        runner = BenchmarkSuiteRunner(settings=settings)

        print("[RERUN_BASELINE]")
        print(f"  experiment_id={experiment_id}")
        print(f"  env_file={env_file if env_file else '<dotenv default or none>'}")
        print(f"  tmp_problems_dir={tmp_dir}")
        print(f"  slugs={len(TRUNCATED_SLUGS)}")
        print("  baseline_overrides:")
        print(f"    LC_BENCH_BASELINE_API_TIMEOUT_SECONDS={os.environ['LC_BENCH_BASELINE_API_TIMEOUT_SECONDS']}")
        print(f"    LC_BENCH_BASELINE_MAX_OUTPUT_TOKENS={os.environ['LC_BENCH_BASELINE_MAX_OUTPUT_TOKENS']}")
        print(f"    LC_BENCH_BASELINE_CODE_MAX_OUTPUT_TOKENS={os.environ['LC_BENCH_BASELINE_CODE_MAX_OUTPUT_TOKENS']}")

        records = runner.run_baseline_batch(problems_dir=tmp_dir, experiment_id=experiment_id)
        accepted = sum(1 for item in records if getattr(item.online_submission, "accepted", False))

        report_dir = settings.reports_dir / experiment_id
        note_path = report_dir / "baseline_rerun_note.json"
        write_json(
            note_path,
            {
                "schema_version": "v1",
                "kind": "baseline_rerun_truncated",
                "experiment_id": experiment_id,
                "env_file": str(env_file) if env_file else "",
                "problems_dir": str(problems_dir),
                "tmp_problems_dir": str(tmp_dir),
                "slugs": TRUNCATED_SLUGS,
                "baseline_overrides": {
                    "LC_BENCH_BASELINE_API_TIMEOUT_SECONDS": float(args.baseline_api_timeout_seconds),
                    "LC_BENCH_BASELINE_MAX_OUTPUT_TOKENS": int(args.baseline_max_output_tokens),
                    "LC_BENCH_BASELINE_CODE_MAX_OUTPUT_TOKENS": int(args.baseline_code_max_output_tokens),
                },
                "summary": {
                    "total": len(records),
                    "accepted": int(accepted),
                },
                "records": [asdict(item) for item in records],
            },
        )

        print("[DONE]")
        print(f"  total={len(records)} accepted={accepted}")
        print(f"  report_dir={report_dir}")
        print(f"  note={note_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
