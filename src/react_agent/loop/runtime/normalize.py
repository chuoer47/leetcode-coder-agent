"""工具参数归一化。"""
from __future__ import annotations

from typing import Any, Callable

from multi_agent.model import Problem

from ...errors import ReactAgentError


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
        raise ReactAgentError(f"{base_name} 缺少代码内容，可用字段: {accepted}")
    payload["content"] = content
    return payload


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
            raise ReactAgentError("template_retrieve 缺少 query")
        payload["query"] = query
        return payload

    raise ReactAgentError(f"不支持的工具: {base_name}")
