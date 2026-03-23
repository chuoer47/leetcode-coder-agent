from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class SingleRunSummary:
    run_id: str
    slug: str
    title: str
    backend: str
    model: str
    output_dir: str
    final_passed: bool
    final_pass_count: int
    total_tests: int
    steps_taken: int
    tool_calls: int
    tool_errors: int
    stopped_reason: str
    online_attempted: bool = False
    online_accepted: bool = False
    online_status_msg: str = ""
    online_submission_id: str = ""
    risk_metrics: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "slug": self.slug,
            "title": self.title,
            "backend": self.backend,
            "model": self.model,
            "output_dir": self.output_dir,
            "final_passed": self.final_passed,
            "final_pass_count": self.final_pass_count,
            "total_tests": self.total_tests,
            "steps_taken": self.steps_taken,
            "tool_calls": self.tool_calls,
            "tool_errors": self.tool_errors,
            "stopped_reason": self.stopped_reason,
            "online_attempted": self.online_attempted,
            "online_accepted": self.online_accepted,
            "online_status_msg": self.online_status_msg,
            "online_submission_id": self.online_submission_id,
            "risk_metrics": dict(self.risk_metrics),
        }
