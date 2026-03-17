from __future__ import annotations

from pathlib import Path
from typing import Any

from .executor import ToolExecutor
from .loader import load_registry_from_config
from .model import ToolCallRequest, ToolCallResult, ToolRuntimeContext


class ToolExecutionService:
    def __init__(self, executor: ToolExecutor):
        self.executor = executor

    @classmethod
    def from_config(cls, config_path: Path | None = None) -> "ToolExecutionService":
        registry = load_registry_from_config(config_path)
        return cls(executor=ToolExecutor(registry))

    def invoke(
        self,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
        context: ToolRuntimeContext | None = None,
        call_id: str = "",
    ) -> ToolCallResult:
        request = ToolCallRequest(
            tool_name=tool_name,
            arguments=arguments or {},
            call_id=call_id,
        )
        return self.executor.execute(request=request, context=context)
