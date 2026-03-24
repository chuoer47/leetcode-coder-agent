from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

from leetcode_multi_agent.model import Problem, RunResult

from .model import ReactTraceEntry, SingleRunSummary


def write_artifacts(
    *,
    output_dir: Path,
    problem: Problem,
    trace: list[ReactTraceEntry],
    retrieved_memories: list[dict[str, Any]],
    final_code: str,
    final_run: RunResult,
    summary: SingleRunSummary,
    working_state: dict[str, Any],
    prompt_working_state_builder: Callable[[dict[str, Any]], dict[str, Any]],
    log_jsonl_per_run: bool,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    (output_dir / "solution.py").write_text(final_code, encoding="utf-8")
    with (output_dir / "react_trace.jsonl").open("w", encoding="utf-8") as f:
        for item in trace:
            f.write(json.dumps(item.to_dict(), ensure_ascii=False) + "\n")
    (output_dir / "react_trace.json").write_text(
        json.dumps([item.to_dict() for item in trace], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (output_dir / "run_summary.json").write_text(
        json.dumps(
            {
                "schema_version": "v2",
                "runner": "mini_codex4lc",
                "summary": summary.to_dict(),
                "problem": problem.to_prompt_payload(),
                "working_state": prompt_working_state_builder(working_state),
                "retrieved_memories": retrieved_memories,
                "final_run": final_run.to_dict(),
                "trace_size": len(trace),
                "logs": {
                    "run_jsonl": str(output_dir / "logs" / "run.jsonl") if log_jsonl_per_run else None,
                },
                "duel_dataset_path": str(working_state.get("duel_dataset_path", "")),
                "online_submission_path": str(working_state.get("online_submission_path", "")),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def placeholder_code(function_name: str) -> str:
    safe_name = function_name.strip() or "solve"
    return (
        f"def {safe_name}(**kwargs):\n"
        "    raise NotImplementedError('mini_codex4lc 未产出可执行代码')\n"
    )


def workspace_solution_path(output_dir: Path) -> Path:
    return output_dir / "workspace" / "solution.py"


def read_workspace_solution(
    *,
    output_dir: Path,
    on_warning: Callable[[str, dict[str, Any]], None] | None = None,
) -> str:
    path = workspace_solution_path(output_dir)
    if not path.exists() or not path.is_file():
        return ""
    try:
        return path.read_text(encoding="utf-8")
    except Exception as exc:
        if on_warning:
            on_warning(
                "workspace.read_solution.warn",
                {
                    "status": "warning",
                    "path": str(path),
                    "error_type": type(exc).__name__,
                    "error_msg": str(exc),
                },
            )
        return ""


def inject_gateway_runtime_context(
    *,
    gateway: Any,
    run_id: str,
    output_dir: Path,
    problem: Problem,
    on_warning: Callable[[str, dict[str, Any]], None] | None = None,
) -> None:
    ctx = getattr(gateway, "runtime_context", None)
    if ctx is None:
        return
    try:
        ctx.run_id = run_id
        metadata = getattr(ctx, "metadata", None)
        if isinstance(metadata, dict):
            metadata["run_root"] = str(output_dir)
            metadata["problem_slug"] = problem.slug
            metadata["problem_function_name"] = problem.function_name
            metadata["problem_tests"] = [item.to_dict() for item in problem.tests]
            metadata["problem_base_tests"] = [item.to_dict() for item in problem.tests]
    except Exception as exc:
        if on_warning:
            on_warning(
                "gateway.runtime_context.warn",
                {
                    "status": "warning",
                    "run_id": run_id,
                    "slug": problem.slug,
                    "error_type": type(exc).__name__,
                    "error_msg": str(exc),
                },
            )
