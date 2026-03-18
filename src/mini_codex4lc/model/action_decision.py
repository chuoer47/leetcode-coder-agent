from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal


ActionType = Literal["tool_call", "state_done", "final_answer"]


@dataclass(frozen=True)
class ActionDecision:
    action_type: ActionType
    thought: str
    tool_name: str = ""
    tool_arguments: dict[str, Any] = field(default_factory=dict)
    state_summary: str = ""
    next_state: str = ""
    candidate_code: str = ""
    oracle_code: str = ""
    approach: str = ""
    time_complexity: str = ""
    space_complexity: str = ""
    final_code: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "action_type": self.action_type,
            "thought": self.thought,
            "tool_name": self.tool_name,
            "tool_arguments": dict(self.tool_arguments),
            "state_summary": self.state_summary,
            "next_state": self.next_state,
            "candidate_code": self.candidate_code,
            "oracle_code": self.oracle_code,
            "approach": self.approach,
            "time_complexity": self.time_complexity,
            "space_complexity": self.space_complexity,
            "final_code": self.final_code,
        }
