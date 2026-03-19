from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class AgentMetrics:
    steps_taken: int = 0
    tool_calls: int = 0
    tool_errors: int = 0
    stopped_reason: str = ""
    base_repairs_used: int = 0
    duel_repairs_used: int = 0
    duel_cases_count: int = 0
    duel_mismatch_total: int = 0
    state_history_count: int = 0
    memory_hits: int = 0
    template_read_calls: int = 0
    template_search_calls: int = 0
    state_done_count: int = 0
    tool_call_successes: int = 0
    tool_call_failures: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "steps_taken": self.steps_taken,
            "tool_calls": self.tool_calls,
            "tool_errors": self.tool_errors,
            "stopped_reason": self.stopped_reason,
            "base_repairs_used": self.base_repairs_used,
            "duel_repairs_used": self.duel_repairs_used,
            "duel_cases_count": self.duel_cases_count,
            "duel_mismatch_total": self.duel_mismatch_total,
            "state_history_count": self.state_history_count,
            "memory_hits": self.memory_hits,
            "template_read_calls": self.template_read_calls,
            "template_search_calls": self.template_search_calls,
            "state_done_count": self.state_done_count,
            "tool_call_successes": self.tool_call_successes,
            "tool_call_failures": self.tool_call_failures,
        }
