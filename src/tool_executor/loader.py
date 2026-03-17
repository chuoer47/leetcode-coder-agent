from __future__ import annotations

import importlib
import json
from pathlib import Path
from typing import Any

from .constants import DEFAULT_CONFIG_RELATIVE_PATH, SCHEMA_VERSION
from .model import ToolDefinition
from .registry import ToolRegistry


def _default_config_path() -> Path:
    return Path(__file__).resolve().parent / DEFAULT_CONFIG_RELATIVE_PATH


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"工具配置文件不存在: {path}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("工具配置必须为 JSON object")
    return payload


def _resolve_handler(handler_path: str):
    if ":" not in handler_path:
        raise ValueError(f"handler 格式错误: {handler_path}，期望 module.path:callable")
    module_name, attr = handler_path.split(":", 1)
    module = importlib.import_module(module_name)
    handler = getattr(module, attr, None)
    if handler is None:
        raise ValueError(f"handler 未找到: {handler_path}")
    if not callable(handler):
        raise ValueError(f"handler 不可调用: {handler_path}")
    return handler


def _build_tool_definition(item: dict[str, Any]) -> ToolDefinition:
    name = str(item.get("name", "")).strip()
    if not name:
        raise ValueError("工具定义缺少 name")

    handler_path = str(item.get("handler", "")).strip()
    if not handler_path:
        raise ValueError(f"工具定义缺少 handler: {name}")
    handler = _resolve_handler(handler_path)

    source = str(item.get("source", "builtin")).strip().lower() or "builtin"
    aliases = item.get("aliases", [])
    if not isinstance(aliases, list):
        raise ValueError(f"aliases 必须为 list: {name}")

    register_source_aliases = bool(item.get("register_source_aliases", True))
    full_aliases = [str(alias).strip() for alias in aliases if str(alias).strip()]
    if register_source_aliases:
        full_aliases.extend([f"{source}:{name}", f"{source}.{name}"])

    return ToolDefinition(
        name=name,
        handler=handler,
        source=source,
        readonly=bool(item.get("readonly", True)),
        approval_required=bool(item.get("approval_required", False)),
        sandbox=str(item.get("sandbox", "auto")).strip() or "auto",
        retry_attempts=max(1, int(item.get("retry_attempts", 1))),
        retry_backoff_seconds=max(0.0, float(item.get("retry_backoff_seconds", 0.0))),
        degrade_to=(str(item.get("degrade_to")).strip() or None) if item.get("degrade_to") is not None else None,
        timeout_seconds=float(item["timeout_seconds"]) if item.get("timeout_seconds") is not None else None,
        description=str(item.get("description", "")).strip(),
        aliases=tuple(full_aliases),
    )


def load_registry_from_config(config_path: Path | None = None) -> ToolRegistry:
    path = config_path or _default_config_path()
    payload = _load_json(path)
    schema_version = str(payload.get("schema_version", "")).strip()
    if schema_version != SCHEMA_VERSION:
        raise ValueError(f"工具配置 schema_version 不匹配: {schema_version} != {SCHEMA_VERSION}")

    tools = payload.get("tools", [])
    if not isinstance(tools, list):
        raise ValueError("tools 必须为 list")

    registry = ToolRegistry()
    for item in tools:
        if not isinstance(item, dict):
            raise ValueError("tools 中每一项必须为 object")
        if not bool(item.get("enabled", True)):
            continue
        definition = _build_tool_definition(item)
        registry.register(definition)
    return registry
