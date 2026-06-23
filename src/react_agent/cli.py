from __future__ import annotations

import argparse
from dataclasses import replace
from pathlib import Path

from .config import load_settings
from .model import SingleAgentPolicy
from .model import ReactAgentSettings
from .loop.runner import ReactAgentRunner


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


def _apply_settings_overrides(settings: ReactAgentSettings, *, debug: bool) -> ReactAgentSettings:
    if debug:
        settings.log_level = "DEBUG"
        settings.log_prompt_mode = "preview"
        settings.log_code_mode = "preview"
        settings.log_preview_chars = max(8000, int(settings.log_preview_chars))
    return settings


def _add_common_run_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--problem", required=True, type=Path)
    parser.add_argument("--env-file", type=Path, default=None, help="react_agent 专用环境文件，默认 .env.react_agent")
    parser.add_argument("--backend", choices=["openai"], default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--max-steps", type=int, default=None)
    parser.add_argument("--max-tool-errors", type=int, default=None)
    parser.add_argument("--observation-window", type=int, default=None)
    parser.add_argument("--observation-preview-chars", type=int, default=None)
    parser.add_argument("--memory-top-k", type=int, default=None)
    parser.add_argument("--disable-memory", action="store_true")
    parser.add_argument("--debug", action="store_true")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="react_agent 单 Agent 命令行")
    sub = parser.add_subparsers(dest="command", required=True)

    run_parser = sub.add_parser("run", help="运行单题（单 ReAct loop + tool executor）")
    _add_common_run_args(run_parser)

    online_parser = sub.add_parser("run-online", help="运行单题并自动提交 LeetCode")
    _add_common_run_args(online_parser)

    return parser


def _run(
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
    *,
    require_online_accept: bool = False,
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

    runner = ReactAgentRunner(settings=settings, policy=policy)
    summary = runner.run_problem(problem, require_online_accept=require_online_accept)

    label = "RUN-ONLINE" if require_online_accept else "RUN"
    if require_online_accept:
        print(
            f"[{label}] slug={summary.slug} backend={summary.backend}/{summary.model} "
            f"local={summary.final_pass_count}/{summary.total_tests} "
            f"online={'AC' if summary.online_accepted else summary.online_status_msg or 'FAIL'} "
            f"submission_id={summary.online_submission_id or '-'} "
            f"steps={summary.steps_taken} tool_calls={summary.tool_calls} tool_errors={summary.tool_errors} "
            f"stop={summary.stopped_reason} "
            f"output={summary.output_dir}"
        )
        return 0 if summary.online_accepted else 1
    else:
        print(
            f"[{label}] slug={summary.slug} backend={summary.backend}/{summary.model} "
            f"pass={summary.final_pass_count}/{summary.total_tests} "
            f"steps={summary.steps_taken} tool_calls={summary.tool_calls} "
            f"tool_errors={summary.tool_errors} stop={summary.stopped_reason} "
            f"output={summary.output_dir}"
        )
        return 0 if summary.final_passed else 1


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command in ("run", "run-online"):
        raise SystemExit(
            _run(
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
                require_online_accept=(args.command == "run-online"),
            )
        )

    parser.print_help()
    raise SystemExit(1)


if __name__ == "__main__":
    main()
