from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..constants import SCHEMA_VERSION
from .tool_error import ToolError


@dataclass
class ToolCallResult:
    tool_name: str
    call_id: str
    success: bool
    attempts: int
    output: Any = None
    error: ToolError | None = None
    routed_source: str = ""
    sandbox: str | None = None
    duration_ms: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)
    schema_version: str = SCHEMA_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "tool_name": self.tool_name,
            "call_id": self.call_id,
            "success": self.success,
            "attempts": self.attempts,
            "output": self.output,
            "error": self.error.to_dict() if self.error else None,
            "routed_source": self.routed_source,
            "sandbox": self.sandbox,
            "duration_ms": round(float(self.duration_ms), 3),
            "metadata": dict(self.metadata),
        }
