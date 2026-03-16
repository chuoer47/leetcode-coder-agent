from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ._helpers import round2


@dataclass
class ScoreAgentContext:
    schema_version: str
    problem: dict[str, Any]
    time_complexity: str
    space_complexity: str
    base_pass_ratio: float
    ext_pass_ratio: float
    risk_score: float
    risk_level: str
    readability_hint: float
    base_elapsed_ms: float
    ext_elapsed_ms_max: float
    test_rounds: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "problem": self.problem,
            "time_complexity": self.time_complexity,
            "space_complexity": self.space_complexity,
            "base_pass_ratio": round2(self.base_pass_ratio),
            "ext_pass_ratio": round2(self.ext_pass_ratio),
            "risk_score": round2(self.risk_score),
            "risk_level": self.risk_level,
            "readability_hint": round2(self.readability_hint),
            "base_elapsed_ms": round2(self.base_elapsed_ms),
            "ext_elapsed_ms_max": round2(self.ext_elapsed_ms_max),
            "test_rounds": self.test_rounds,
        }
