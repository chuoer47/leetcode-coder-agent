from __future__ import annotations

import pytest

from tool_executor.model import ToolCallRequest, ToolDefinition, ToolRuntimeContext
from tool_executor.registry import ToolRegistry
from tool_executor.router import ToolRouter


def _noop(_args: dict, _ctx: ToolRuntimeContext):
    return {"ok": True}


def _build_router() -> ToolRouter:
    registry = ToolRegistry()
    registry.register(
        ToolDefinition(
            name="load_problem",
            source="builtin",
            handler=_noop,
            aliases=("builtin:load_problem", "builtin.load_problem"),
        )
    )
    return ToolRouter(registry)


def test_route_plain_name() -> None:
    router = _build_router()
    decision = router.route(ToolCallRequest(tool_name="load_problem"))
    assert decision.resolved_tool_name == "load_problem"
    assert decision.source == "builtin"


def test_route_with_source_prefix() -> None:
    router = _build_router()
    decision = router.route(ToolCallRequest(tool_name="builtin:load_problem"))
    assert decision.resolved_tool_name == "load_problem"


def test_route_unknown_tool() -> None:
    router = _build_router()
    with pytest.raises(KeyError):
        router.route(ToolCallRequest(tool_name="builtin:missing"))
