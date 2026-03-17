from __future__ import annotations

from dataclasses import dataclass

from .tool_definition import ToolDefinition


@dataclass(frozen=True)
class ToolRouteDecision:
    requested_tool_name: str
    resolved_tool_name: str
    source: str
    definition: ToolDefinition
