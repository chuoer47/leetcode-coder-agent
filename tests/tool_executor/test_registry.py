from __future__ import annotations

import pytest

from tool_executor.model import ToolDefinition, ToolRuntimeContext
from tool_executor.registry import ToolRegistry


def _noop(_args: dict, _ctx: ToolRuntimeContext):
    return {"ok": True}


def test_registry_register_and_get_with_alias() -> None:
    registry = ToolRegistry()
    definition = ToolDefinition(
        name="load_problem",
        handler=_noop,
        aliases=("builtin:load_problem", "builtin.load_problem"),
    )
    registry.register(definition)

    assert registry.has("load_problem")
    assert registry.has("builtin:load_problem")
    assert registry.get("builtin.load_problem").name == "load_problem"


def test_registry_reject_duplicate_name() -> None:
    registry = ToolRegistry()
    registry.register(ToolDefinition(name="x", handler=_noop))
    with pytest.raises(ValueError):
        registry.register(ToolDefinition(name="x", handler=_noop))


def test_registry_reject_alias_conflict() -> None:
    registry = ToolRegistry()
    registry.register(ToolDefinition(name="tool_a", handler=_noop, aliases=("shared",)))

    with pytest.raises(ValueError):
        registry.register(ToolDefinition(name="tool_b", handler=_noop, aliases=("shared",)))
