from __future__ import annotations

import argparse
from dataclasses import replace
from pathlib import Path

from leetcode_benchmark.config import load_settings as load_benchmark_settings
from leetcode_benchmark.suite import BenchmarkSuiteRunner

from .config import load_settings
from .model import SingleAgentPolicy
from .model import MiniCodexSettings
from .runner import MiniCodexRunner


def _apply_policy_overrides(
    policy: SingleAgentPolicy,
    *,
    max_steps: int | None,
    max_tool_errors: int | None,
    observation_window: int | None,
    observation_preview_chars: int | None,
    disable_memory: bool,
    memory_top_k: int | None,
) -> SingleAgentPolicy:
    updated = policy

    if max_steps is not None and max_steps > 0:
        updated = replace(updated, max_steps=max_steps)
    if max_tool_errors is not None and max_tool_errors >= 0:
        updated = replace(updated, max_tool_errors=max_tool_errors)
    if observation_window is not None and observation_window > 0:
        updated = replace(updated, observation_window=observation_window)
    if observation_preview_chars is not None and observation_preview_chars >= 80:
        updated = replace(updated, observation_preview_chars=observation_preview_chars)
    if disable_memory:
        updated = replace(updated, enable_memory_retrieval=False)
    if memory_top_k is not None and memory_top_k > 0:
        updated = replace(updated, memory_top_k=memory_top_k)

    return updated


def _apply_settings_overrides(settings: MiniCodexSettings, *, debug: bool) -> MiniCodexSettings:
    if debug:
        settings.log_level = "DEBUG"
        settings.log_prompt_mode = "preview"
        settings.log_code_mode = "preview"
        settings.log_preview_chars = max(8000, int(settings.log_preview_chars))
    return settings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="mini_codex4lc 单 Agent 命令行")
    sub = parser.add_subparsers(dest="command", required=True)

    run_parser = sub.add_parser("run", help="运行单题（单 ReAct loop + tool executor）")
    run_parser.add_argument("--problem", required=True, type=Path)
    run_parser.add_argument("--env-file", type=Path, default=None, help="mini_codex4lc 专用环境文件，默认 .env.mini_codex4lc")
    run_parser.add_argument("--backend", choices=["openai"], default=None)
    run_parser.add_argument("--model", default=None)
    run_parser.add_argument("--max-steps", type=int, default=None)
    run_parser.add_argument("--max-tool-errors", type=int, default=None)
    run_parser.add_argument("--observation-window", type=int, default=None)
    run_parser.add_argument("--observation-preview-chars", type=int, default=None)
    run_parser.add_argument("--memory-top-k", type=int, default=None)
    run_parser.add_argument("--disable-memory", action="store_true")
    run_parser.add_argument("--debug", action="store_true")

    online_parser = sub.add_parser("run-online", help="运行单题并自动提交 LeetCode")
    online_parser.add_argument("--problem", required=True, type=Path)
    online_parser.add_argument("--env-file", type=Path, default=None, help="mini_codex4lc 专用环境文件，默认 .env.mini_codex4lc")
    online_parser.add_argument("--backend", choices=["openai"], default=None)
    online_parser.add_argument("--model", default=None)
    online_parser.add_argument("--max-steps", type=int, default=None)
    online_parser.add_argument("--max-tool-errors", type=int, default=None)
    online_parser.add_argument("--observation-window", type=int, default=None)
    online_parser.add_argument("--observation-preview-chars", type=int, default=None)
    online_parser.add_argument("--memory-top-k", type=int, default=None)
    online_parser.add_argument("--disable-memory", action="store_true")
    online_parser.add_argument("--debug", action="store_true")

    return parser


def run_one(
    problem: Path,
    env_file: Path | None,
    backend: str | None,
    model: str | None,
    max_steps: int | None,
    max_tool_errors: int | None,
    observation_window: int | None,
    observation_preview_chars: int | None,
    memory_top_k: int | None,
    disable_memory: bool,
    debug: bool,
) -> int:
    settings = load_settings(
        backend_override=backend,
        model_override=model,
        env_file=env_file,
    )
    settings = _apply_settings_overrides(settings, debug=debug)

    policy = _apply_policy_overrides(
        SingleAgentPolicy.from_settings(settings),
        max_steps=max_steps,
        max_tool_errors=max_tool_errors,
        observation_window=observation_window,
        observation_preview_chars=observation_preview_chars,
        disable_memory=disable_memory,
        memory_top_k=memory_top_k,
    )

    runner = MiniCodexRunner(settings=settings, policy=policy)
    summary = runner.run_problem(problem)
    print(
        f"[RUN] slug={summary.slug} backend={summary.backend}/{summary.model} "
        f"pass={summary.final_pass_count}/{summary.total_tests} "
        f"steps={summary.steps_taken} tool_calls={summary.tool_calls} "
        f"tool_errors={summary.tool_errors} stop={summary.stopped_reason} "
        f"output={summary.output_dir}"
    )
    return 0 if summary.final_passed else 1


def run_online(
    problem: Path,
    env_file: Path | None,
    backend: str | None,
    model: str | None,
    max_steps: int | None,
    max_tool_errors: int | None,
    observation_window: int | None,
    observation_preview_chars: int | None,
    memory_top_k: int | None,
    disable_memory: bool,
    debug: bool,
) -> int:
    bench_settings = load_benchmark_settings(
        env_file=env_file,
        backend_override=backend,
        model_override=model,
    )
    runtime_settings = _apply_settings_overrides(bench_settings.runtime_settings, debug=debug)

    policy = _apply_policy_overrides(
        SingleAgentPolicy.from_settings(runtime_settings),
        max_steps=max_steps,
        max_tool_errors=max_tool_errors,
        observation_window=observation_window,
        observation_preview_chars=observation_preview_chars,
        disable_memory=disable_memory,
        memory_top_k=memory_top_k,
    )

    runner = BenchmarkSuiteRunner(settings=bench_settings, policy=policy)
    record = runner.run_agent_single(problem_path=problem, experiment_id=f"single_online_{problem.stem}")
    print(
        f"[RUN-ONLINE] slug={record.slug} backend={record.backend}/{record.model} "
        f"local={record.local_eval.passed_tests}/{record.local_eval.total_tests} "
        f"online={'AC' if record.online_submission.accepted else record.online_submission.status_msg or 'FAIL'} "
        f"submission_id={record.online_submission.submission_id or '-'} "
        f"output={record.output_dir}"
    )
    return 0 if record.online_submission.accepted else 1


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "run":
        raise SystemExit(
            run_one(
                problem=args.problem,
                env_file=args.env_file,
                backend=args.backend,
                model=args.model,
                max_steps=args.max_steps,
                max_tool_errors=args.max_tool_errors,
                observation_window=args.observation_window,
                observation_preview_chars=args.observation_preview_chars,
                memory_top_k=args.memory_top_k,
                disable_memory=args.disable_memory,
                debug=args.debug,
            )
        )

    if args.command == "run-online":
        raise SystemExit(
            run_online(
                problem=args.problem,
                env_file=args.env_file,
                backend=args.backend,
                model=args.model,
                max_steps=args.max_steps,
                max_tool_errors=args.max_tool_errors,
                observation_window=args.observation_window,
                observation_preview_chars=args.observation_preview_chars,
                memory_top_k=args.memory_top_k,
                disable_memory=args.disable_memory,
                debug=args.debug,
            )
        )

    parser.print_help()
    raise SystemExit(1)


if __name__ == "__main__":
    main()
