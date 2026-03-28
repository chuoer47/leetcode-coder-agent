from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ._helpers import round2


@dataclass
class ReviewResult:
    decision: str
    rationale: str
    issues: list[str]
    improved_code: str | None = None
    risk_level: str = "medium"
    risk_score: float = 50.0
    risk_tags: list[str] = field(default_factory=list)
    next_action: str = "stop"

    def to_dict(self) -> dict[str, Any]:
        return {
            "decision": self.decision,
            "rationale": self.rationale,
            "issues": self.issues,
            "improved_code": self.improved_code,
            "risk_level": self.risk_level,
            "risk_score": round2(self.risk_score),
            "risk_tags": self.risk_tags,
            "next_action": self.next_action,
        }
