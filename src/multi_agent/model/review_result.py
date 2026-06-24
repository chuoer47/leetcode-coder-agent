from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from ._helpers import clamp, round2


class ReviewResult(BaseModel):
    """ReviewerAgent LLM 响应 schema。"""

    schema_version: str = Field(default="v1", exclude=True)
    decision: str = Field(description="审稿决策：accept 或 revise")
    rationale: str = Field(description="审稿理由")
    issues: list[str] = Field(default_factory=list, description="发现的问题列表")
    improved_code: str | None = Field(default=None, description="改进后的代码（decision=revise 时提供）")
    risk_level: str = Field(default="medium", description="风险等级：low / medium / high")
    risk_score: float = Field(default=50.0, description="风险分数 0-100")
    risk_tags: list[str] = Field(default_factory=list, description="风险标签，如 off-by-one, TLE-risk 等")
    next_action: str = Field(default="stop", description="下一步动作：stop 或 retest")

    @field_validator("decision", mode="before")
    @classmethod
    def normalize_decision(cls, v: Any) -> str:
        value = str(v or "").strip().lower()
        if value not in ("accept", "revise"):
            raise ValueError(f"decision 必须是 accept 或 revise，收到: {value}")
        return value

    @field_validator("rationale", mode="before")
    @classmethod
    def coerce_rationale(cls, v: Any) -> str:
        value = str(v or "").strip()
        if not value:
            raise ValueError("rationale 不能为空")
        return value

    @field_validator("issues", mode="before")
    @classmethod
    def coerce_issues(cls, v: Any) -> list[str]:
        if not isinstance(v, list):
            raise ValueError("issues 必须是列表")
        return [str(item) for item in v]

    @field_validator("risk_score", mode="before")
    @classmethod
    def clamp_risk_score(cls, v: Any) -> float:
        return clamp(float(v or 50.0), 0.0, 100.0)

    @model_validator(mode="before")
    @classmethod
    def infer_risk_level(cls, values: dict[str, Any]) -> dict[str, Any]:
        """如果 risk_level 为空或非法，从 risk_score 推断。"""
        risk_level = str(values.get("risk_level", "")).strip().lower()
        if risk_level not in ("low", "medium", "high"):
            risk_score = float(values.get("risk_score", 50.0))
            if risk_score >= 70:
                values["risk_level"] = "high"
            elif risk_score <= 30:
                values["risk_level"] = "low"
            else:
                values["risk_level"] = "medium"
        return values

    @field_validator("risk_tags", mode="before")
    @classmethod
    def coerce_risk_tags(cls, v: Any) -> list[str]:
        if not isinstance(v, list):
            return []
        return [str(item) for item in v]

    @field_validator("next_action", mode="before")
    @classmethod
    def normalize_next_action(cls, v: Any) -> str:
        value = str(v or "").strip().lower()
        if value not in ("stop", "retest"):
            return "stop"
        return value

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
