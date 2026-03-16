from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ._helpers import round2


@dataclass
class VoteResult:
    correctness_score: float
    complexity_score: float
    reviewer_risk_score: float
    concise_score: float
    stability_score: float
    total_score: float
    tie_break_pass_count: int
    tie_break_efficiency: float
    tie_break_code_len: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "correctness_score": round2(self.correctness_score),
            "complexity_score": round2(self.complexity_score),
            "reviewer_risk_score": round2(self.reviewer_risk_score),
            "concise_score": round2(self.concise_score),
            "stability_score": round2(self.stability_score),
            "total_score": round2(self.total_score),
            "tie_break_pass_count": self.tie_break_pass_count,
            "tie_break_efficiency": round2(self.tie_break_efficiency),
            "tie_break_code_len": self.tie_break_code_len,
        }
