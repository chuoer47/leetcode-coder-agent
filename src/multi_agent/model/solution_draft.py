from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator


class SolutionDraft(BaseModel):
    """SolverAgent LLM 响应 schema。"""

    schema_version: str = Field(default="v1", exclude=True)
    approach: str = Field(default="", description="算法思路概述")
    time_complexity: str = Field(default="unknown", description="时间复杂度，如 O(n)")
    space_complexity: str = Field(default="unknown", description="空间复杂度，如 O(1)")
    code: str = Field(description="完整 Python 代码，必须包含题目要求的顶层函数")
    solver_profile: str = Field(default="baseline", exclude=True)

    @field_validator("approach", "time_complexity", "space_complexity", mode="before")
    @classmethod
    def coerce_str(cls, v: Any) -> str:
        return str(v or "")

    @field_validator("code", mode="before")
    @classmethod
    def coerce_code(cls, v: Any) -> str:
        return str(v or "").strip()

    @field_validator("code")
    @classmethod
    def code_must_not_be_empty(cls, v: str) -> str:
        if not v:
            raise ValueError("code 不能为空")
        return v

    def to_dict(self) -> dict[str, str]:
        return {
            "approach": self.approach,
            "time_complexity": self.time_complexity,
            "space_complexity": self.space_complexity,
            "code": self.code,
            "solver_profile": self.solver_profile,
        }
