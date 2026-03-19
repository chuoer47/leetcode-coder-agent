from __future__ import annotations

from pathlib import Path
from typing import Any

from .model import AgentMetrics, ExperimentRunRecord, ExperimentSummary, LLMMetrics, LocalEvalMetrics
from .utils import load_jsonl, read_json


def llm_metrics_from_log(log_path: Path) -> LLMMetrics:
    events = load_jsonl(log_path)
    calls = 0
    errors = 0
    fallback_count = 0
    total_duration_ms = 0.0
    prompt_tokens: int | None = 0
    completion_tokens: int | None = 0
    total_tokens: int | None = 0
    any_usage = False

    for event in events:
        name = str(event.get("event", "")).strip()
        if name == "llm.request":
            calls += 1
        elif name == "llm.error":
            errors += 1
            total_duration_ms += float(event.get("duration_ms", 0.0) or 0.0)
        elif name == "llm.request.fallback":
            fallback_count += 1
        elif name == "llm.response":
            total_duration_ms += float(event.get("duration_ms", 0.0) or 0.0)
            if event.get("prompt_tokens") is not None:
                any_usage = True
                prompt_tokens = int(prompt_tokens or 0) + int(event.get("prompt_tokens") or 0)
            if event.get("completion_tokens") is not None:
                any_usage = True
                completion_tokens = int(completion_tokens or 0) + int(event.get("completion_tokens") or 0)
            if event.get("total_tokens") is not None:
                any_usage = True
                total_tokens = int(total_tokens or 0) + int(event.get("total_tokens") or 0)

    if not any_usage:
        prompt_tokens = None
        completion_tokens = None
        total_tokens = None

    return LLMMetrics(
        calls=calls,
        errors=errors,
        fallback_count=fallback_count,
        total_duration_ms=total_duration_ms,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
    )


def local_eval_from_payload(payload: dict[str, Any], failed_top_k: int = 3) -> LocalEvalMetrics:
    results = payload.get("results", [])
    failed_samples: list[dict[str, Any]] = []
    if isinstance(results, list):
        for item in results:
            if not isinstance(item, dict):
                continue
            if bool(item.get("passed", False)):
                continue
            failed_samples.append(
                {
                    "input": item.get("input"),
                    "expected": item.get("expected"),
                    "actual": item.get("actual"),
                    "error": item.get("error"),
                }
            )
            if len(failed_samples) >= max(1, int(failed_top_k)):
                break

    return LocalEvalMetrics(
        total_tests=int(payload.get("total", 0) or 0),
        passed_tests=int(payload.get("passed_count", 0) or 0),
        failed_tests=int(payload.get("failed_count", 0) or 0),
        pass_ratio=float(payload.get("pass_ratio", 0.0) or 0.0),
        elapsed_ms=float(payload.get("elapsed_ms", 0.0) or 0.0),
        all_passed=bool(payload.get("all_passed", False)),
        runtime_error_type=str(payload.get("runtime_error_type", "") or ""),
        runtime_error=str(payload.get("runtime_error", "") or ""),
        failed_samples=failed_samples,
    )


def agent_metrics_from_output(output_dir: Path) -> AgentMetrics:
    summary_path = output_dir / "run_summary.json"
    state_path = output_dir / "state_machine.json"
    trace_path = output_dir / "react_trace.json"
    if not summary_path.exists():
        return AgentMetrics()

    run_summary = read_json(summary_path)
    summary = run_summary.get("summary") if isinstance(run_summary.get("summary"), dict) else {}
    working_state = run_summary.get("working_state") if isinstance(run_summary.get("working_state"), dict) else {}
    retrieved_memories = run_summary.get("retrieved_memories") if isinstance(run_summary.get("retrieved_memories"), list) else []
    trace = read_json(trace_path) if trace_path.exists() else []
    if not isinstance(trace, list):
        trace = []
    state_machine = read_json(state_path) if state_path.exists() else {}
    if not isinstance(state_machine, dict):
        state_machine = {}

    template_read_calls = 0
    template_search_calls = 0
    state_done_count = 0
    tool_call_successes = 0
    tool_call_failures = 0
    for item in trace:
        if not isinstance(item, dict):
            continue
        action_type = str(item.get("action_type", "")).strip()
        tool_name = str(item.get("tool_name", "")).strip()
        status = str(item.get("status", "")).strip()
        if action_type == "state_done":
            state_done_count += 1
        if action_type == "tool_call" and status == "ok":
            tool_call_successes += 1
        if action_type == "tool_call" and status == "error":
            tool_call_failures += 1
        if tool_name == "shell_read_file":
            template_read_calls += 1
        if tool_name == "shell_search_text":
            template_search_calls += 1

    duel_run = working_state.get("duel_run") if isinstance(working_state.get("duel_run"), dict) else {}
    history = state_machine.get("history") if isinstance(state_machine.get("history"), list) else []

    return AgentMetrics(
        steps_taken=int(summary.get("steps_taken", 0) or 0),
        tool_calls=int(summary.get("tool_calls", 0) or 0),
        tool_errors=int(summary.get("tool_errors", 0) or 0),
        stopped_reason=str(summary.get("stopped_reason", "") or ""),
        base_repairs_used=int(state_machine.get("base_repairs_used", 0) or 0),
        duel_repairs_used=int(state_machine.get("duel_repairs_used", 0) or 0),
        duel_cases_count=int(working_state.get("duel_cases_count", 0) or 0),
        duel_mismatch_total=int(duel_run.get("mismatch_total", 0) or 0),
        state_history_count=len(history),
        memory_hits=len(retrieved_memories),
        template_read_calls=template_read_calls,
        template_search_calls=template_search_calls,
        state_done_count=state_done_count,
        tool_call_successes=tool_call_successes,
        tool_call_failures=tool_call_failures,
    )


def online_failure_type(record: ExperimentRunRecord) -> str:
    online = record.online_submission
    if online.accepted:
        return "AC"
    if online.submit_error_type:
        return f"submit_error:{online.submit_error_type}"
    if online.prepare_error_type:
        return f"prepare_error:{online.prepare_error_type}"
    if online.poll_error_type:
        return f"poll_error:{online.poll_error_type}"

    msg = online.status_msg.strip().lower()
    if not msg and not online.finished:
        return "unfinished"
    mapping = {
        "accepted": "AC",
        "通过": "AC",
        "wrong answer": "WA",
        "time limit exceeded": "TLE",
        "memory limit exceeded": "MLE",
        "runtime error": "RE",
        "compile error": "CE",
        "output limit exceeded": "OLE",
    }
    return mapping.get(msg, msg or "unknown")


def build_summary(experiment_id: str, mode: str, records: list[ExperimentRunRecord]) -> ExperimentSummary:
    total = len(records)
    accepted_count = sum(1 for item in records if item.online_submission.accepted)
    finished_submission_count = sum(1 for item in records if item.online_submission.finished)
    attempted_submission_count = sum(1 for item in records if item.online_submission.attempted)
    avg_wall_clock_ms = sum(item.wall_clock_ms for item in records) / total if total else 0.0
    avg_llm_duration_ms = sum(item.llm_metrics.total_duration_ms for item in records) / total if total else 0.0
    avg_local_pass_ratio = sum(item.local_eval.pass_ratio for item in records) / total if total else 0.0

    token_values = [item.llm_metrics.total_tokens for item in records if item.llm_metrics.total_tokens is not None]
    avg_total_tokens = (sum(int(value) for value in token_values) / len(token_values)) if token_values else None

    failure_distribution: dict[str, int] = {}
    for item in records:
        key = online_failure_type(item)
        failure_distribution[key] = failure_distribution.get(key, 0) + 1

    extra: dict[str, Any] = {}
    if mode == "agent" and total:
        agent_records = [item.agent_metrics for item in records if item.agent_metrics is not None]
        if agent_records:
            extra = {
                "avg_steps_taken": round(sum(item.steps_taken for item in agent_records) / len(agent_records), 2),
                "avg_tool_calls": round(sum(item.tool_calls for item in agent_records) / len(agent_records), 2),
                "avg_tool_errors": round(sum(item.tool_errors for item in agent_records) / len(agent_records), 2),
                "avg_duel_cases_count": round(sum(item.duel_cases_count for item in agent_records) / len(agent_records), 2),
            }

    return ExperimentSummary(
        schema_version="v1",
        experiment_id=experiment_id,
        mode=mode,
        total_runs=total,
        accepted_count=accepted_count,
        accepted_rate=(accepted_count / total) if total else 0.0,
        finished_submission_count=finished_submission_count,
        attempted_submission_count=attempted_submission_count,
        avg_wall_clock_ms=avg_wall_clock_ms,
        avg_total_tokens=avg_total_tokens,
        avg_llm_duration_ms=avg_llm_duration_ms,
        avg_local_pass_ratio=avg_local_pass_ratio,
        failure_type_distribution=failure_distribution,
        extra=extra,
    )
