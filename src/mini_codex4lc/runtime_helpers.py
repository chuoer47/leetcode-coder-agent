from __future__ import annotations

import json
from typing import Any, Callable

from leetcode_multi_agent.model import Problem

from .errors import MiniCodexError


def _first_nonempty_text(payload: dict[str, Any], keys: tuple[str, ...]) -> str:
    for key in keys:
        value = str(payload.get(key, "") or "")
        if value.strip():
            return value
    return ""


def _normalize_workspace_write_content(base_name: str, payload: dict[str, Any]) -> dict[str, Any]:
    alias_map = {
        "workspace_write_solution": ("content", "code", "final_code", "candidate_code", "source", "text"),
        "workspace_write_oracle": ("content", "oracle_code", "code", "source", "text"),
        "workspace_write_gen_cases": ("content", "gen_cases_code", "code", "source", "text"),
    }
    content = _first_nonempty_text(payload, alias_map.get(base_name, ("content",)))
    if not content:
        accepted = ", ".join(alias_map.get(base_name, ("content",)))
        raise MiniCodexError(f"{base_name} 缺少代码内容，可用字段: {accepted}")
    payload["content"] = content
    return payload


def preview(value: Any, max_chars: int) -> str:
    try:
        text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    except Exception:
        text = repr(value)
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "...(truncated)"


def build_memory_query(problem: Problem) -> str:
    return "\n".join(
        [
            problem.slug,
            problem.title,
            problem.description,
            "\n".join(problem.constraints),
        ]
    )


def normalize_tool_arguments(
    *,
    tool_name: str,
    arguments: dict[str, Any],
    problem: Problem,
    working_state: dict[str, Any],
    settings: Any,
    policy: Any,
    canonicalize: Callable[[str], str],
) -> dict[str, Any]:
    base_name = canonicalize(tool_name)
    payload = dict(arguments)

    if base_name in {"workspace_write_solution", "workspace_write_oracle", "workspace_write_gen_cases"}:
        payload = _normalize_workspace_write_content(base_name, payload)
        payload.setdefault("timeout_seconds", float(settings.timeout_seconds))
        return payload

    if base_name in {"workspace_read_solution", "workspace_read_oracle", "workspace_read_gen_cases"}:
        payload.setdefault("start_line", 1)
        payload.setdefault("end_line", 0)
        payload.setdefault("max_chars", int(policy.observation_preview_chars))
        payload.setdefault("timeout_seconds", float(settings.timeout_seconds))
        return payload

    if base_name == "workspace_apply_unified_diff":
        payload.setdefault("timeout_seconds", float(settings.timeout_seconds))
        return payload

    if base_name == "workspace_run_solution_tests":
        payload.setdefault("timeout_seconds", float(settings.timeout_seconds))
        return payload

    if base_name == "workspace_leetcode_run":
        payload.setdefault("timeout_seconds", float(settings.timeout_seconds))
        return payload

    if base_name == "workspace_leetcode_submit":
        payload.setdefault("slug", problem.slug)
        payload.setdefault("function_name", problem.function_name)
        payload.setdefault("lang", "python3")
        payload.setdefault("wait", True)
        payload.setdefault("poll_interval_seconds", 2.0)
        payload.setdefault("max_polls", 30)
        payload.setdefault(
            "timeout_seconds",
            float(getattr(settings, "leetcode_submit_timeout_seconds", settings.timeout_seconds)),
        )
        return payload

    if base_name == "workspace_generate_duel_dataset":
        payload.setdefault("base_tests", [item.to_dict() for item in problem.tests])
        payload.setdefault("max_cases", int(policy.duel_max_cases))
        payload.setdefault("mutations_per_case", 2)
        payload.setdefault("max_small_cases", min(64, int(policy.duel_max_cases)))
        payload.setdefault("max_extreme_cases", 12)
        payload.setdefault("seed", int(settings.generated_test_seed))
        payload.setdefault("timeout_seconds", float(settings.generated_test_timeout_seconds))
        return payload

    if base_name == "workspace_run_duel":
        payload.setdefault("top_k", int(policy.duel_top_k))
        payload.setdefault("timeout_seconds", float(settings.generated_test_timeout_seconds))
        return payload

    if base_name == "retrieve_memories":
        payload.setdefault("query_text", build_memory_query(problem))
        payload.setdefault("top_k", int(policy.memory_top_k))
        return payload

    if base_name == "template_retrieve":
        query = str(payload.get("query", "")).strip()
        if not query:
            query = "\n".join(
                [
                    str(problem.title).strip(),
                    str(problem.description).strip(),
                    "\n".join(problem.constraints[:5]),
                    str(working_state.get("approach", "")).strip(),
                ]
            ).strip()
        if not query:
            raise MiniCodexError("template_retrieve 缺少 query")
        payload["query"] = query
        return payload

    raise MiniCodexError(f"不支持的工具: {base_name}")


def compact_run_result(run_payload: dict[str, Any], failed_top_k: int = 2) -> dict[str, Any]:
    results = run_payload.get("results", [])
    failed = []
    if isinstance(results, list):
        failed = [item for item in results if isinstance(item, dict) and not bool(item.get("passed", False))]
    return {
        "total": int(run_payload.get("total", len(results) if isinstance(results, list) else 0)),
        "passed_count": int(run_payload.get("passed_count", 0)),
        "failed_count": int(run_payload.get("failed_count", len(failed))),
        "pass_ratio": float(run_payload.get("pass_ratio", 0.0)),
        "elapsed_ms": float(run_payload.get("elapsed_ms", 0.0)),
        "runtime_error_type": str(run_payload.get("runtime_error_type", "")),
        "runtime_error": str(run_payload.get("runtime_error", "")),
        "failed_samples": failed[: max(1, failed_top_k)],
    }


def compact_duel_result(duel_payload: dict[str, Any]) -> dict[str, Any]:
    mismatches = duel_payload.get("mismatches", [])
    if not isinstance(mismatches, list):
        mismatches = []
    return {
        "total": int(duel_payload.get("total", 0)),
        "passed": int(duel_payload.get("passed", 0)),
        "failed": int(duel_payload.get("failed", 0)),
        "pass_ratio": float(duel_payload.get("pass_ratio", 0.0)),
        "elapsed_ms": float(duel_payload.get("elapsed_ms", 0.0)),
        "all_passed": bool(duel_payload.get("all_passed", False)),
        "mismatch_total": int(duel_payload.get("mismatch_total", len(mismatches))),
        "mismatches": mismatches[:2],
        "runtime_error_type": str(duel_payload.get("runtime_error_type", "")),
        "runtime_error": str(duel_payload.get("runtime_error", "")),
    }


def prompt_working_state(working_state: dict[str, Any]) -> dict[str, Any]:
    return {
        "workspace": working_state.get(
            "workspace",
            {
                "solution_written": False,
                "oracle_written": False,
                "cases_generated": False,
                "patches_applied": 0,
            },
        ),
        "approach": str(working_state.get("approach", "")),
        "time_complexity": str(working_state.get("time_complexity", "")),
        "space_complexity": str(working_state.get("space_complexity", "")),
        "base_run": working_state.get("base_run_summary", {}),
        "online_submission": working_state.get("online_submission_summary", {}),
        "duel_cases_count": int(working_state.get("duel_cases_count", 0)),
        "duel_case_summary": working_state.get("duel_case_summary", {}),
        "duel_dataset_path": str(working_state.get("duel_dataset_path", "")),
        "duel_run": working_state.get("duel_run_summary", {}),
        "template_retrieval": {
            "message": str(working_state.get("template_message", "")),
            "count": int(working_state.get("template_count", 0)),
            "templates": working_state.get("template_codes", []),
        },
    }


def apply_decision_state_updates(working_state: dict[str, Any], decision: Any) -> None:
    if decision.approach.strip():
        working_state["approach"] = decision.approach
    if decision.time_complexity.strip():
        working_state["time_complexity"] = decision.time_complexity
    if decision.space_complexity.strip():
        working_state["space_complexity"] = decision.space_complexity


def on_tool_success(
    *,
    tool_name: str,
    output: Any,
    working_state: dict[str, Any],
    canonicalize: Callable[[str], str],
) -> None:
    base_name = canonicalize(tool_name)
    if not isinstance(output, dict):
        return

    if base_name == "workspace_write_solution":
        ws = dict(working_state.get("workspace", {}))
        ws["solution_written"] = True
        working_state["workspace"] = ws
        return

    if base_name == "workspace_write_oracle":
        ws = dict(working_state.get("workspace", {}))
        ws["oracle_written"] = True
        working_state["workspace"] = ws
        return

    if base_name == "workspace_apply_unified_diff":
        ws = dict(working_state.get("workspace", {}))
        ws["patches_applied"] = int(ws.get("patches_applied", 0)) + 1
        working_state["workspace"] = ws
        return

    if base_name == "workspace_run_solution_tests":
        working_state["base_run"] = output
        working_state["base_run_summary"] = compact_run_result(output)
        return

    if base_name == "workspace_leetcode_run":
        working_state["base_run"] = output
        working_state["base_run_summary"] = compact_run_result(output)
        return

    if base_name == "workspace_leetcode_submit":
        diagnostics = output.get("diagnostics")
        if not isinstance(diagnostics, dict):
            diagnostics = {}
        working_state["online_submission_summary"] = {
            "slug": str(output.get("slug", "") or ""),
            "submission_id": str(output.get("submission_id", "") or ""),
            "finished": bool(output.get("finished", False)),
            "accepted": bool(output.get("accepted", False)),
            "state": str(output.get("state", "") or ""),
            "status_msg": str(output.get("status_msg", "") or ""),
            "status_runtime": str(output.get("status_runtime", "") or ""),
            "status_memory": str(output.get("status_memory", "") or ""),
            "compare_result": str(output.get("compare_result", "") or ""),
            "poll_count": int(output.get("poll_count", 0) or 0),
            "poll_error_type": str(output.get("poll_error_type", "") or ""),
            "poll_error_message": str(output.get("poll_error_message", "") or ""),
            "diagnostics": {
                "total_correct": int(diagnostics.get("total_correct", 0) or 0),
                "total_testcases": int(diagnostics.get("total_testcases", 0) or 0),
                "last_testcase": str(diagnostics.get("last_testcase", ""))[:300],
                "expected_output": str(diagnostics.get("expected_output", ""))[:300],
                "code_output": str(diagnostics.get("code_output", ""))[:300],
            },
            "artifact_path": str(output.get("artifact_path", "") or ""),
        }
        working_state["online_submission_path"] = str(output.get("artifact_path", "") or "")
        return

    if base_name == "workspace_generate_duel_dataset":
        cases = output.get("cases", [])
        if isinstance(cases, list):
            working_state["duel_cases_count"] = len(cases)
        else:
            working_state["duel_cases_count"] = 0
        working_state["duel_dataset_path"] = str(output.get("artifact_path", "") or "")
        working_state["duel_case_summary"] = {
            "generated_count": output.get("generated_count"),
            "source_count": output.get("source_count"),
            "seed": output.get("seed"),
            "truncated": output.get("truncated"),
            "strategy": output.get("strategy"),
            "categories": output.get("categories", {}),
            "artifact_path": output.get("artifact_path", ""),
        }
        ws = dict(working_state.get("workspace", {}))
        ws["cases_generated"] = True
        working_state["workspace"] = ws
        return

    if base_name == "workspace_run_duel":
        working_state["duel_run"] = output
        working_state["duel_run_summary"] = compact_duel_result(output)
        return

    if base_name == "template_retrieve":
        raw_templates = output.get("templates", [])
        templates: list[str] = []
        if isinstance(raw_templates, list):
            templates = [str(item) for item in raw_templates if str(item).strip()]
        working_state["template_codes"] = templates
        working_state["template_count"] = len(templates)
        working_state["template_message"] = str(output.get("message", "")).strip()


def summarize_tool_output(
    *,
    tool_name: str,
    output: Any,
    observation_preview_chars: int,
    canonicalize: Callable[[str], str],
) -> str:
    base_name = canonicalize(tool_name)
    max_chars = int(observation_preview_chars)

    if base_name == "workspace_run_solution_tests" and isinstance(output, dict):
        return preview(compact_run_result(output), max_chars=max_chars)

    if base_name == "workspace_leetcode_run" and isinstance(output, dict):
        summary = compact_run_result(output)
        summary["mode"] = str(output.get("mode", "") or "leetcode_local_run")
        summary["slug"] = str(output.get("slug", ""))
        return preview(summary, max_chars=max_chars)

    if base_name == "workspace_leetcode_submit" and isinstance(output, dict):
        diagnostics = output.get("diagnostics")
        if not isinstance(diagnostics, dict):
            diagnostics = {}
        summary = {
            "slug": output.get("slug"),
            "submission_id": output.get("submission_id"),
            "finished": output.get("finished"),
            "accepted": output.get("accepted"),
            "state": output.get("state"),
            "status_msg": output.get("status_msg"),
            "status_runtime": output.get("status_runtime"),
            "status_memory": output.get("status_memory"),
            "compare_result": output.get("compare_result"),
            "poll_count": output.get("poll_count"),
            "poll_error_type": output.get("poll_error_type"),
            "poll_error_message": output.get("poll_error_message"),
            "diagnostics": {
                "total_correct": diagnostics.get("total_correct"),
                "total_testcases": diagnostics.get("total_testcases"),
                "last_testcase": diagnostics.get("last_testcase"),
                "expected_output": diagnostics.get("expected_output"),
                "code_output": diagnostics.get("code_output"),
            },
            "artifact_path": output.get("artifact_path"),
        }
        return preview(summary, max_chars=max_chars)

    if base_name in {"workspace_write_solution", "workspace_write_oracle", "workspace_write_gen_cases"} and isinstance(output, dict):
        summary = {
            "filename": output.get("filename"),
            "bytes_written": output.get("bytes_written"),
        }
        return preview(summary, max_chars=max_chars)

    if base_name in {"workspace_read_solution", "workspace_read_oracle", "workspace_read_gen_cases"} and isinstance(output, dict):
        summary = {
            "filename": output.get("filename"),
            "line_start": output.get("line_start"),
            "line_end": output.get("line_end"),
            "total_lines": output.get("total_lines"),
            "truncated": output.get("truncated"),
            "content_preview": str(output.get("content", ""))[:800],
        }
        return preview(summary, max_chars=max_chars)

    if base_name == "workspace_apply_unified_diff" and isinstance(output, dict):
        summary = {
            "applied": output.get("applied"),
            "changed_files": output.get("changed_files", []),
            "stats": output.get("stats", {}),
        }
        return preview(summary, max_chars=max_chars)

    if base_name == "workspace_generate_duel_dataset" and isinstance(output, dict):
        summary = {
            "generated_count": output.get("generated_count"),
            "source_count": output.get("source_count"),
            "seed": output.get("seed"),
            "truncated": output.get("truncated"),
            "strategy": output.get("strategy"),
            "categories": output.get("categories", {}),
            "artifact_path": output.get("artifact_path", ""),
        }
        return preview(summary, max_chars=max_chars)

    if base_name == "workspace_run_duel" and isinstance(output, dict):
        summary = {
            "total": output.get("total"),
            "passed": output.get("passed"),
            "failed": output.get("failed"),
            "pass_ratio": output.get("pass_ratio"),
            "mismatch_total": output.get("mismatch_total"),
            "runtime_error_type": output.get("runtime_error_type"),
            "runtime_error": output.get("runtime_error"),
            "mismatches": output.get("mismatches", [])[:2],
        }
        return preview(summary, max_chars=max_chars)

    if base_name == "template_retrieve" and isinstance(output, dict):
        summary = {
            "message": str(output.get("message", "")).strip(),
            "template_count": len(output.get("templates", [])) if isinstance(output.get("templates"), list) else 0,
            "templates_preview": [
                str(item)[:200]
                for item in (output.get("templates", [])[:2] if isinstance(output.get("templates"), list) else [])
            ],
        }
        return preview(summary, max_chars=max_chars)

    return preview(output, max_chars=max_chars)
