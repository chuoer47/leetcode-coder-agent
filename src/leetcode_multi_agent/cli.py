from __future__ import annotations

import argparse
from pathlib import Path

from .config import load_settings
from .orchestrator import MultiAgentOrchestrator


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="leetcode-multi-agent CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    run_parser = sub.add_parser("run", help="Run one problem")
    run_parser.add_argument("--problem", required=True, type=Path)
    run_parser.add_argument("--backend", choices=["stub", "openai"], default=None)
    run_parser.add_argument("--model", default=None)

    run_all_parser = sub.add_parser("run-all", help="Run all problems in a directory")
    run_all_parser.add_argument("--problems-dir", type=Path, default=Path("examples/problems"))
    run_all_parser.add_argument("--backend", choices=["stub", "openai"], default=None)
    run_all_parser.add_argument("--model", default=None)

    list_parser = sub.add_parser("list-runs", help="List recent runs from SQLite")
    list_parser.add_argument("--limit", type=int, default=20)

    return parser


def run_one(problem: Path, backend: str | None, model: str | None) -> int:
    settings = load_settings(backend_override=backend, model_override=model)
    orchestrator = MultiAgentOrchestrator(settings)
    summary = orchestrator.run_problem(problem)
    print(
        f"[RUN] slug={summary.slug} backend={summary.backend}/{summary.model} "
        f"pass={summary.final_pass_count}/{summary.total_tests} output={summary.output_dir}"
    )
    return 0 if summary.final_passed else 1


def run_all(problems_dir: Path, backend: str | None, model: str | None) -> int:
    settings = load_settings(backend_override=backend, model_override=model)
    orchestrator = MultiAgentOrchestrator(settings)

    problem_files = sorted(problems_dir.glob("*.json"))
    if not problem_files:
        print(f"No problem json files found under: {problems_dir}")
        return 1

    failed = 0
    for problem_file in problem_files:
        summary = orchestrator.run_problem(problem_file)
        print(
            f"[RUN] slug={summary.slug} backend={summary.backend}/{summary.model} "
            f"pass={summary.final_pass_count}/{summary.total_tests} output={summary.output_dir}"
        )
        if not summary.final_passed:
            failed += 1

    print(f"[DONE] total={len(problem_files)} failed={failed}")
    return 0 if failed == 0 else 1


def list_runs(limit: int) -> int:
    settings = load_settings()
    orchestrator = MultiAgentOrchestrator(settings)
    rows = orchestrator.storage.list_recent_runs(limit=limit)
    if not rows:
        print("No runs found.")
        return 0

    for row in rows:
        print(
            f"{row['created_at']} run_id={row['run_id']} slug={row['slug']} "
            f"backend={row['backend']}/{row['model']} "
            f"pass={row['final_pass_count']}/{row['total_tests']}"
        )
    return 0


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "run":
        raise SystemExit(run_one(problem=args.problem, backend=args.backend, model=args.model))
    if args.command == "run-all":
        raise SystemExit(run_all(problems_dir=args.problems_dir, backend=args.backend, model=args.model))
    if args.command == "list-runs":
        raise SystemExit(list_runs(limit=args.limit))

    parser.print_help()
    raise SystemExit(1)


if __name__ == "__main__":
    main()
