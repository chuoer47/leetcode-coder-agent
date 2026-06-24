from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator


class TestAgentGenerationPayload(BaseModel):
    """TestAgent LLM 响应 schema。"""

    model_config = {"frozen": True}

    schema_version: str = Field(default="v1", exclude=True)
    test_plan: dict[str, Any] = Field(description="测试计划，包含 categories/estimated_count/rationale")
    generator_script: str = Field(description="Python 脚本，print 输出 JSON 数组 [{input, expected, unordered?}]")

    @field_validator("test_plan", mode="before")
    @classmethod
    def coerce_test_plan(cls, v: Any) -> dict[str, Any]:
        if not isinstance(v, dict):
            raise ValueError("test_plan 必须是对象")
        return v

    @field_validator("generator_script", mode="before")
    @classmethod
    def coerce_generator_script(cls, v: Any) -> str:
        value = str(v or "").strip()
        if not value:
            raise ValueError("generator_script 不能为空")
        return value
