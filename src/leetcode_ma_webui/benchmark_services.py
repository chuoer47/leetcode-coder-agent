from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

from leetcode_benchmark.config import load_settings
from leetcode_benchmark.model import ExperimentRunRecord
from leetcode_benchmark.report import write_experiment_report
from leetcode_benchmark.suite import BenchmarkSuiteRunner
from leetcode_benchmark.utils import build_run_id
from mini_codex4lc.model import SingleAgentPolicy

from .payload_utils import to_optional_bool, to_optional_int


def _apply_policy_overrides(
    policy: SingleAgentPolicy,
    *,
    max_steps: int | None,
    max_tool_errors: int | None,
    observation_window: int | None,
    memory_top_k: int | None,
    disable_memory: bool,
    enable_duel: bool | None,
) -> SingleAgentPolicy:
    updated = policy
    if max_steps is not None and max_steps > 0:
        updated = replace(updated, max_steps=max_steps)
    if max_tool_errors is not None and max_tool_errors >= 0:
        updated = replace(updated, max_tool_errors=max_tool_errors)
    if observation_window is not None and observation_window > 0:
        updated = replace(updated, observation_window=observation_window)
    if memory_top_k is not None and memory_top_k > 0:
        updated = replace(updated, memory_top_k=memory_top_k)
    if disable_memory:
        updated = replace(updated, enable_memory_retrieval=False)
    if enable_duel is not None:
        updated = replace(updated, enable_duel=enable_duel)
    return updated


def _record_snapshot(record: ExperimentRunRecord) -> dict[str, Any]:
    return {
        "mode": record.mode,
        "run_id": record.run_id,
        "slug": record.slug,
        "title": record.title,
        "difficulty": record.difficulty,
        "output_dir": record.output_dir,
        "wall_clock_ms": round(float(record.wall_clock_ms), 2),
        "llm_metrics": record.llm_metrics.to_dict(),
        "local_eval": record.local_eval.to_dict(),
        "online_submission": record.online_submission.to_dict(),
        "agent_metrics": record.agent_metrics.to_dict() if record.agent_metrics is not None else None,
        "artifacts": dict(record.artifacts),
        "error_type": record.error_type,
        "error_message": record.error_message,
    }


def _comparison_payload(
    *,
    baseline: ExperimentRunRecord,
    agent: ExperimentRunRecord,
) -> dict[str, Any]:
    return {
        "slug": agent.slug or baseline.slug,
        "title": agent.title or baseline.title,
        "difficulty": agent.difficulty or baseline.difficulty,
        "baseline_local": f"{baseline.local_eval.passed_tests}/{baseline.local_eval.total_tests}",
        "agent_local": f"{agent.local_eval.passed_tests}/{agent.local_eval.total_tests}",
        "baseline_online": "AC" if baseline.online_submission.accepted else (baseline.online_submission.status_msg or "FAIL"),
        "agent_online": "AC" if agent.online_submission.accepted else (agent.online_submission.status_msg or "FAIL"),
        "baseline_wall_clock_ms": round(float(baseline.wall_clock_ms), 2),
        "agent_wall_clock_ms": round(float(agent.wall_clock_ms), 2),
        "baseline_total_tokens": baseline.llm_metrics.total_tokens,
        "agent_total_tokens": agent.llm_metrics.total_tokens,
        "baseline_output_dir": baseline.output_dir,
        "agent_output_dir": agent.output_dir,
    }


def run_single_baseline(payload: dict[str, Any]) -> dict[str, Any]:
    problem_path_raw = str(payload.get("problem_path", "")).strip()
    if not problem_path_raw:
        raise ValueError("problem_path 不能为空")
    problem_path = Path(problem_path_raw)
    if not problem_path.exists() or not problem_path.is_file():
        raise FileNotFoundError(f"题目文件不存在: {problem_path}")

    settings = load_settings(
        env_file=payload.get("env_file") or None,
        backend_override=payload.get("backend") or None,
        model_override=payload.get("model") or None,
    )
    runner = BenchmarkSuiteRunner(settings=settings)
    experiment_id = str(payload.get("experiment_id", "")).strip() or build_run_id("web-baseline", problem_path.stem)
    baseline = runner.run_baseline_single(problem_path=problem_path, experiment_id=experiment_id)
    return {
        "experiment_id": experiment_id,
        "problem_path": str(problem_path),
        "baseline": _record_snapshot(baseline),
    }


def run_single_benchmark(payload: dict[str, Any]) -> dict[str, Any]:
    problem_path_raw = str(payload.get("problem_path", "")).strip()
    if not problem_path_raw:
        raise ValueError("problem_path 不能为空")
    problem_path = Path(problem_path_raw)
    if not problem_path.exists() or not problem_path.is_file():
        raise FileNotFoundError(f"题目文件不存在: {problem_path}")

    settings = load_settings(
        env_file=payload.get("env_file") or None,
        backend_override=payload.get("backend") or None,
        model_override=payload.get("model") or None,
    )
    policy = _apply_policy_overrides(
        SingleAgentPolicy.from_settings(settings.runtime_settings),
        max_steps=to_optional_int(payload.get("max_steps")),
        max_tool_errors=to_optional_int(payload.get("max_tool_errors")),
        observation_window=to_optional_int(payload.get("observation_window")),
        memory_top_k=to_optional_int(payload.get("memory_top_k")),
        disable_memory=bool(to_optional_bool(payload.get("disable_memory"))),
        enable_duel=to_optional_bool(payload.get("enable_duel")),
    )
    runner = BenchmarkSuiteRunner(settings=settings, policy=policy)
    experiment_id = str(payload.get("experiment_id", "")).strip() or build_run_id("web-benchmark", problem_path.stem)

    baseline = runner.run_baseline_single(problem_path=problem_path, experiment_id=experiment_id)
    agent = runner.run_agent_single(problem_path=problem_path, experiment_id=experiment_id)

    report_path = settings.reports_dir / experiment_id / "comparison_report.md"
    write_experiment_report(
        experiment_id=experiment_id,
        baseline_records=[baseline],
        agent_records=[agent],
        output_path=report_path,
    )
    report_preview = report_path.read_text(encoding="utf-8")[:8000] if report_path.exists() else ""

    return {
        "experiment_id": experiment_id,
        "problem_path": str(problem_path),
        "report_path": str(report_path),
        "report_preview": report_preview,
        "baseline": _record_snapshot(baseline),
        "agent": _record_snapshot(agent),
        "comparison": _comparison_payload(baseline=baseline, agent=agent),
    }
