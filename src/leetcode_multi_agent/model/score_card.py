from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ._helpers import round2


@dataclass
class ScoreCard:
    correctness: float
    efficiency: float
    robustness: float
    readability: float
    total: float
    mistake_tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "correctness": round2(self.correctness),
            "efficiency": round2(self.efficiency),
            "robustness": round2(self.robustness),
            "readability": round2(self.readability),
            "total": round2(self.total),
            "mistake_tags": self.mistake_tags,
        }
