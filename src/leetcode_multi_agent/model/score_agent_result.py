from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ._helpers import round2
from .score_card import ScoreCard


@dataclass
class ScoreAgentResult:
    confidence: float
    rationale: dict[str, str]
    scorecard: ScoreCard
    source: str = "agent"
    schema_version: str = "v1"

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "confidence": round2(self.confidence),
            "rationale": self.rationale,
            "scorecard": self.scorecard.to_dict(),
            "source": self.source,
        }
