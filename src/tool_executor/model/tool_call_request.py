from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolCallRequest:
    tool_name: str
    arguments: dict[str, Any] = field(default_factory=dict)
    call_id: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        name = self.tool_name.strip()
        if not name:
            raise ValueError("tool_name 不能为空")
        self.tool_name = name
        if not isinstance(self.arguments, dict):
            raise TypeError("arguments 必须是 dict")
        self.arguments = dict(self.arguments)
        if not isinstance(self.metadata, dict):
            raise TypeError("metadata 必须是 dict")
        self.metadata = dict(self.metadata)
