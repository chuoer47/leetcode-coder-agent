from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class AgentMetrics:
    steps_taken: int = 0
    tool_calls: int = 0
    tool_errors: int = 0
    stopped_reason: str = ""
    duel_cases_count: int = 0
    duel_mismatch_total: int = 0
    memory_hits: int = 0
    tool_stats: dict[str, dict[str, int]] | None = None

    def to_dict(self) -> dict[str, Any]:
        tool_stats: dict[str, dict[str, int]] = {}
        if isinstance(self.tool_stats, dict):
            for tool_name, stats in self.tool_stats.items():
                if not isinstance(stats, dict):
                    continue
                tool_stats[str(tool_name)] = {
                    "calls": int(stats.get("calls", 0) or 0),
                    "ok": int(stats.get("ok", 0) or 0),
                    "error": int(stats.get("error", 0) or 0),
                }
        return {
            "steps_taken": self.steps_taken,
            "tool_calls": self.tool_calls,
            "tool_errors": self.tool_errors,
            "stopped_reason": self.stopped_reason,
            "duel_cases_count": self.duel_cases_count,
            "duel_mismatch_total": self.duel_mismatch_total,
            "memory_hits": self.memory_hits,
            "tool_stats": tool_stats,
        }
