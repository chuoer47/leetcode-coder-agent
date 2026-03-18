from __future__ import annotations

import json
from typing import Any

from ..constants import SCHEMA_VERSION
from ..model import ReactTraceEntry, SingleAgentPolicy, StateName
from .loader import load_prompt, reload_prompts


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


def build_state_react_user_prompt(
    *,
    problem: dict[str, Any],
    retrieved_memories: list[dict[str, Any]],
    trace_tail: list[ReactTraceEntry],
    turn_index: int,
    policy: SingleAgentPolicy,
    available_tools: list[dict[str, Any]],
    working_state: dict[str, Any],
    state_name: StateName,
    state_goal: str,
    state_exit_criteria: str,
    transition_options: list[StateName],
    state_metrics: dict[str, Any],
) -> str:
    payload = _with_schema(
        {
            "task": "state_react_step",
            "turn_index": turn_index,
            "state": {
                "name": state_name,
                "goal": state_goal,
                "exit_criteria": state_exit_criteria,
                "allowed_tools": available_tools,
                "transition_options": transition_options,
            },
            "policy": {
                "max_steps": policy.max_steps,
                "state_max_turns": policy.state_max_turns,
                "max_tool_errors": policy.max_tool_errors,
                "observation_window": policy.observation_window,
                "duel_top_k": policy.duel_top_k,
                "duel_max_cases": policy.duel_max_cases,
            },
            "problem": _problem_payload(problem),
            "retrieved_memories": retrieved_memories,
            "state_metrics": state_metrics,
            "working_state": working_state,
            "trace_tail": [item.to_dict() for item in trace_tail],
        }
    )
    return json.dumps(payload, ensure_ascii=False, indent=2)


__all__ = [
    "build_state_react_user_prompt",
    "load_prompt",
    "reload_prompts",
]
