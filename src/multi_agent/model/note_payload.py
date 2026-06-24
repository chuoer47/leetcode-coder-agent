from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator


class NotePayload(BaseModel):
    """NoteWriterAgent LLM 响应 schema。"""

    model_config = {"frozen": True}

    schema_version: str = Field(default="v1", exclude=True)
    template_card: str = Field(description="模板卡片内容，描述算法模式与关键洞察")
    reflection: str = Field(description="解题反思，总结得失")
    mistake_patterns: list[str] = Field(default_factory=list, description="常见错误模式列表")
    trigger_signals: list[str] = Field(default_factory=list, description="触发信号：问题特征列表，用于未来匹配")

    @field_validator("template_card", "reflection", mode="before")
    @classmethod
    def coerce_non_empty_str(cls, v: Any) -> str:
        value = str(v or "").strip()
        if not value:
            raise ValueError("字段不能为空")
        return value

    @field_validator("mistake_patterns", "trigger_signals", mode="before")
    @classmethod
    def coerce_str_list(cls, v: Any) -> list[str]:
        if not isinstance(v, list):
            raise ValueError("必须是列表")
        return [str(item) for item in v]
