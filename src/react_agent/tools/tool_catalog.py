from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..errors import ReactAgentError


# LLM 可能输出旧版工具名，这里做兼容映射
LEGACY_TOOL_NAME_MAP = {
    "run_solution_tests": "workspace_run_solution_tests",
    "generate_duel_dataset": "workspace_generate_duel_dataset",
    "run_duel": "workspace_run_duel",
}

DEFAULT_TOOL_ALLOWLIST_PATH = Path(__file__).resolve().parent / "resources" / "tool_allowlist.v2.json"


def strip_tool_prefix(tool_name: str) -> str:
    name = str(tool_name or "").strip()
    if ":" in name:
        name = name.split(":", 1)[1].strip()
    if "." in name:
        left, right = name.split(".", 1)
        if left.strip().lower() in {"builtin", "mcp", "special"}:
            name = right.strip()
    return name


def canonical_tool_name(tool_name: str) -> str:
    stripped = strip_tool_prefix(tool_name)
    return LEGACY_TOOL_NAME_MAP.get(stripped, stripped)


def resolve_allowlist_path(config_path: str) -> Path:
    raw = str(config_path or "").strip()
    if raw:
        return Path(raw).expanduser().resolve()
    return DEFAULT_TOOL_ALLOWLIST_PATH


def load_tool_allowlist(*, profile: str, config_path: str) -> set[str]:
    path = resolve_allowlist_path(config_path)
    if not path.exists() or not path.is_file():
        raise ReactAgentError(f"工具白名单配置不存在: {path}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ReactAgentError(f"工具白名单配置解析失败: {path}: {exc}") from exc

    if not isinstance(payload, dict):
        raise ReactAgentError("工具白名单配置必须为 JSON 对象")
    profiles = payload.get("profiles")
    if not isinstance(profiles, dict):
        raise ReactAgentError("工具白名单配置缺少 profiles 对象")

    selected_profile = str(profile or payload.get("default_profile", "default")).strip() or "default"
    selected = profiles.get(selected_profile)
    if not isinstance(selected, dict):
        raise ReactAgentError(f"工具白名单 profile 不存在: {selected_profile}")
    raw_tools = selected.get("allowed_tools", [])
    if not isinstance(raw_tools, list):
        raise ReactAgentError("工具白名单 allowed_tools 必须为数组")

    result: set[str] = set()
    for item in raw_tools:
        canonical = canonical_tool_name(str(item))
        if canonical:
            result.add(canonical)
    if not result:
        raise ReactAgentError(f"工具白名单为空: profile={selected_profile}")
    return result


def select_allowed_tool_names(
    *,
    base_allowed_tools: set[str],
    enable_duel: bool,
    enable_memory_retrieval: bool,
) -> set[str]:
    allowed = set(base_allowed_tools)
    if not bool(enable_duel):
        allowed.discard("workspace_write_oracle")
        allowed.discard("workspace_read_oracle")
        allowed.discard("workspace_generate_duel_dataset")
        allowed.discard("workspace_run_duel")
    if not bool(enable_memory_retrieval):
        allowed.discard("retrieve_memories")
    return allowed


def build_allowed_tool_catalog(
    *,
    available_tools: list[dict[str, Any]],
    allowed_tools: set[str],
) -> list[dict[str, Any]]:
    selected: dict[str, dict[str, Any]] = {}
    selected_exact: dict[str, bool] = {}
    for item in available_tools:
        raw_name = str(item.get("name", ""))
        stripped = strip_tool_prefix(raw_name)
        canonical = LEGACY_TOOL_NAME_MAP.get(stripped, stripped)
        if canonical not in allowed_tools:
            continue

        is_exact = stripped == canonical
        entry = {
            "name": canonical,
            "description": str(item.get("description", "")).strip(),
            "readonly": bool(item.get("readonly", True)),
        }
        if canonical not in selected:
            selected[canonical] = entry
            selected_exact[canonical] = is_exact
            continue
        if is_exact and not bool(selected_exact.get(canonical, False)):
            selected[canonical] = entry
            selected_exact[canonical] = True

    return [selected[name] for name in sorted(selected.keys())]
