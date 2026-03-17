from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ReactTraceEntry:
    turn_index: int
    action_type: str
    tool_name: str
    thought: str
    observation_summary: str
    status: str
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "turn_index": self.turn_index,
            "action_type": self.action_type,
            "tool_name": self.tool_name,
            "thought": self.thought,
            "observation_summary": self.observation_summary,
            "status": self.status,
            "metadata": dict(self.metadata),
        }
