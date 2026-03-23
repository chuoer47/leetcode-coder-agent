from __future__ import annotations

import json
from typing import Any

from ..constants import SCHEMA_VERSION
from ..model import ReactTraceEntry, SingleAgentPolicy
from .loader import load_prompt, load_prompt_optional, load_prompt_profile_map, reload_prompts


def _problem_payload(problem: dict[str, Any]) -> dict[str, Any]:
    tests = problem.get("tests", [])
    sample_tests = tests[:3] if isinstance(tests, list) else []
    return {
        "slug": problem.get("slug", ""),
        "title": problem.get("title", ""),
        "description": problem.get("description", ""),
        "function_name": problem.get("function_name", ""),
        "signature": problem.get("signature", ""),
        "constraints": problem.get("constraints", []),
        "sample_tests": sample_tests,
        "tests_total": len(tests) if isinstance(tests, list) else 0,
    }


def _with_schema(payload: dict[str, Any]) -> dict[str, Any]:
    data = dict(payload)
    data["schema_version"] = SCHEMA_VERSION
    return data


def _tool_catalog_markdown(available_tools: list[dict[str, Any]]) -> str:
    rows: list[str] = []
    for item in available_tools:
        name = str(item.get("name", "")).strip()
        if not name:
            continue
        readonly = "readonly" if bool(item.get("readonly", True)) else "mutable"
        desc = str(item.get("description", "")).strip() or "-"
        rows.append(f"- `{name}` [{readonly}]: {desc}")

    if not rows:
        rows.append("- (none)")

    payload = {
        "available_tools": [
            {
                "name": str(item.get("name", "")).strip(),
                "readonly": bool(item.get("readonly", True)),
                "description": str(item.get("description", "")).strip(),
            }
            for item in available_tools
            if str(item.get("name", "")).strip()
        ]
    }
    catalog_json = json.dumps(payload, ensure_ascii=False, indent=2)
    return "\n".join(
        [
            "## Runtime Tool Catalog",
            "Only tools listed below are callable in this turn.",
            "",
            *rows,
            "",
            "```json",
            catalog_json,
            "```",
        ]
    ).strip()


def build_react_loop_system_prompt(
    *,
    available_tools: list[dict[str, Any]],
    profile: str | None = None,
    config_path: str | None = None,
) -> str:
    profile_map = load_prompt_profile_map(profile=profile, config_path=config_path)

    # 兼容旧配置：仅声明了 react_loop_system 时，保持可用。
    if "react_loop_system" in profile_map:
        legacy = load_prompt("react_loop_system", profile=profile, config_path=config_path).strip()
        return "\n\n".join([legacy, _tool_catalog_markdown(available_tools)]).strip()

    core = load_prompt("react_loop_system_core", profile=profile, config_path=config_path).strip()
    tool_rules = load_prompt_optional("react_loop_tooling_rules", profile=profile, config_path=config_path).strip()
    contract = load_prompt_optional("react_loop_output_contract", profile=profile, config_path=config_path).strip()
    examples = load_prompt_optional("react_loop_examples", profile=profile, config_path=config_path).strip()

    sections = [core]
    if tool_rules:
        sections.append(tool_rules)
    sections.append(_tool_catalog_markdown(available_tools))
    if contract:
        sections.append(contract)
    if examples:
        sections.append(examples)
    return "\n\n".join(item for item in sections if item).strip()


def build_react_loop_user_prompt(
    *,
    problem: dict[str, Any],
    retrieved_memories: list[dict[str, Any]],
    trace_tail: list[ReactTraceEntry],
    turn_index: int,
    policy: SingleAgentPolicy,
    available_tools: list[dict[str, Any]],
    working_state: dict[str, Any],
    loop_metrics: dict[str, Any],
) -> str:
    payload = _with_schema(
        {
            "task": "react_loop_step",
            "turn_index": turn_index,
            "policy": {
                "max_steps": policy.max_steps,
                "max_tool_errors": policy.max_tool_errors,
                "observation_window": policy.observation_window,
                "duel_top_k": policy.duel_top_k,
                "duel_max_cases": policy.duel_max_cases,
                "enable_duel": policy.enable_duel,
                "enable_memory_retrieval": policy.enable_memory_retrieval,
                "memory_top_k": policy.memory_top_k,
            },
            "problem": _problem_payload(problem),
            "retrieved_memories": retrieved_memories,
            "available_tools": available_tools,
            "working_state": working_state,
            "loop_metrics": loop_metrics,
            "trace_tail": [item.to_dict() for item in trace_tail],
        }
    )
    return json.dumps(payload, ensure_ascii=False, indent=2)


__all__ = [
    "build_react_loop_system_prompt",
    "build_react_loop_user_prompt",
    "load_prompt",
    "reload_prompts",
]
