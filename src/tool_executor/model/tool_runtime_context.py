from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable


ApprovalCallback = Callable[[str, "ToolCallRequest"], bool]


@dataclass
class ToolRuntimeContext:
    run_id: str = ""
    settings: Any | None = None
    allow_mutation: bool = False
    approved_tools: set[str] = field(default_factory=set)
    approval_callback: ApprovalCallback | None = None
    sandbox_preference: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.approved_tools = {item.strip() for item in self.approved_tools if str(item).strip()}
        if not isinstance(self.metadata, dict):
            raise TypeError("metadata 必须是 dict")
        self.metadata = dict(self.metadata)

    def is_tool_approved(self, tool_name: str, request: "ToolCallRequest") -> bool:
        if self.allow_mutation:
            return True
        if tool_name in self.approved_tools:
            return True
        if self.approval_callback is not None:
            return bool(self.approval_callback(tool_name, request))
        return False


from .tool_call_request import ToolCallRequest
