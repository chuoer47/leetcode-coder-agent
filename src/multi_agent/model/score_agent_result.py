from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator

from ._helpers import clamp, round2
from .score_card import ScoreCard


class ScoreAgentResult(BaseModel):
    """ScoreAgent LLM 响应 schema。"""

    schema_version: str = Field(default="v1", exclude=True)
    confidence: float = Field(description="对评分结果的置信度 0-1")
    rationale: dict[str, str] = Field(default_factory=dict, description="每个维度的评分理由")
    scorecard: ScoreCard = Field(description="评分卡")
    source: str = Field(default="agent", exclude=True)

    @field_validator("confidence", mode="before")
    @classmethod
    def clamp_confidence(cls, v: Any) -> float:
        return clamp(float(v or 0), 0.0, 1.0)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "confidence": round2(self.confidence),
            "rationale": self.rationale,
            "scorecard": self.scorecard.to_dict(),
            "source": self.source,
        }
