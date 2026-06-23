"""工作状态管理与工具成功回调。"""
from __future__ import annotations

from typing import Any, Callable

from .runtime_compact import compact_duel_result, compact_online_submission, compact_run_result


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
        working_state["online_submission_summary"] = compact_online_submission(output)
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
