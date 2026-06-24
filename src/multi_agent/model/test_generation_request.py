from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator

from ._helpers import round2


class TestGenerationRequest(BaseModel):
    """ReviewerAgent 测试生成请求 schema。"""

    schema_version: str = Field(default="v1", exclude=True)
    should_generate: bool = Field(description="是否需要生成扩展测试")
    reason: str = Field(description="决定理由")
    priority: str = Field(default="medium", description="优先级：low / medium / high")
    focus_categories: list[str] = Field(default_factory=list, description="测试焦点类别")
    max_cases: int = Field(default=200, description="最大测试用例数")
    seed: int = Field(default=42, description="随机种子，用于可复现生成")
    max_generation_seconds: float = Field(default=10.0, description="最大生成耗时（秒）")

    @field_validator("reason", mode="before")
    @classmethod
    def coerce_reason(cls, v: Any) -> str:
        value = str(v or "").strip()
        if not value:
            raise ValueError("reason 不能为空")
        return value

    @field_validator("priority", mode="before")
    @classmethod
    def normalize_priority(cls, v: Any) -> str:
        value = str(v or "medium").strip().lower()
        if value not in ("low", "medium", "high"):
            raise ValueError(f"priority 必须是 low/medium/high，收到: {value}")
        return value

    @field_validator("focus_categories", mode="before")
    @classmethod
    def normalize_categories(cls, v: Any) -> list[str]:
        if not isinstance(v, list):
            raise ValueError("focus_categories 必须是列表")
        return [str(item).strip().lower() for item in v if str(item).strip()]

    @field_validator("max_cases", mode="before")
    @classmethod
    def floor_max_cases(cls, v: Any) -> int:
        return max(1, int(v or 200))

    @field_validator("max_generation_seconds", mode="before")
    @classmethod
    def floor_timeout(cls, v: Any) -> float:
        return max(1.0, float(v or 10.0))

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "should_generate": self.should_generate,
            "reason": self.reason,
            "priority": self.priority,
            "focus_categories": self.focus_categories,
            "max_cases": self.max_cases,
            "seed": self.seed,
            "max_generation_seconds": round2(self.max_generation_seconds),
        }
