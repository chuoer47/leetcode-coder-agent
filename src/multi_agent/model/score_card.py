from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator

from ._helpers import clamp, round2


class ScoreCard(BaseModel):
    """评分卡（0-100 分制）。"""

    correctness: float = Field(description="正确性得分 0-100")
    efficiency: float = Field(description="效率得分 0-100")
    robustness: float = Field(description="健壮性得分 0-100")
    readability: float = Field(description="可读性得分 0-100")
    total: float = Field(description="综合得分 0-100")
    mistake_tags: list[str] = Field(default_factory=list, description="错误标签列表")

    @field_validator("correctness", "efficiency", "robustness", "readability", "total", mode="before")
    @classmethod
    def clamp_score(cls, v: Any) -> float:
        return clamp(float(v or 0), 0.0, 100.0)

    def to_dict(self) -> dict[str, Any]:
        return {
            "correctness": round2(self.correctness),
            "efficiency": round2(self.efficiency),
            "robustness": round2(self.robustness),
            "readability": round2(self.readability),
            "total": round2(self.total),
            "mistake_tags": self.mistake_tags,
        }
