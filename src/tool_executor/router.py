from __future__ import annotations

from .constants import SUPPORTED_TOOL_SOURCES
from .model import ToolCallRequest, ToolRouteDecision
from .registry import ToolRegistry


class ToolRouter:
    def __init__(self, registry: ToolRegistry):
        self.registry = registry

    @staticmethod
    def _split_source_hint(tool_name: str) -> tuple[str | None, str]:
        name = tool_name.strip()
        if ":" in name:
            source, rest = name.split(":", 1)
            source = source.strip().lower()
            rest = rest.strip()
            if source in SUPPORTED_TOOL_SOURCES and rest:
                return source, rest
        if "." in name:
            source, rest = name.split(".", 1)
            source = source.strip().lower()
            rest = rest.strip()
            if source in SUPPORTED_TOOL_SOURCES and rest:
                return source, rest
        return None, name

    def route(self, request: ToolCallRequest) -> ToolRouteDecision:
        source_hint, base_name = self._split_source_hint(request.tool_name)

        candidates = [request.tool_name.strip(), base_name]
        if source_hint:
            candidates.insert(0, f"{source_hint}:{base_name}")
            candidates.insert(1, f"{source_hint}.{base_name}")

        seen: set[str] = set()
        for name in candidates:
            key = name.strip()
            if not key or key in seen:
                continue
            seen.add(key)
            if not self.registry.has(key):
                continue
            definition = self.registry.get(key)
            if source_hint and definition.source != source_hint:
                continue
            return ToolRouteDecision(
                requested_tool_name=request.tool_name,
                resolved_tool_name=definition.name,
                source=definition.source,
                definition=definition,
            )

        raise KeyError(f"无法路由工具: {request.tool_name}")
