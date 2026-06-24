from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


ActionType = Literal["tool_call", "final_answer"]


class ActionDecision(BaseModel):
    """React Agent LLM 响应 schema。"""

    model_config = {"frozen": True}

    schema_version: str = Field(default="v2", exclude=True)
    action_type: ActionType = Field(description="动作类型：tool_call 或 final_answer")
    thought: str = Field(default="", description="当前判断、下一步动作、失败时的兜底方案")
    tool_name: str = Field(default="", description="工具名称（action_type=tool_call 时必填）")
    tool_arguments: dict[str, Any] = Field(default_factory=dict, description="工具参数（action_type=tool_call 时必填）")
    candidate_code: str = Field(default="", description="候选解法代码")
    oracle_code: str = Field(default="", description="标准答案代码（用于对拍）")
    approach: str = Field(default="", description="算法思路")
    time_complexity: str = Field(default="", description="时间复杂度")
    space_complexity: str = Field(default="", description="空间复杂度")
    final_code: str = Field(default="", description="最终提交代码（action_type=final_answer 时提供）")

    def to_dict(self) -> dict[str, Any]:
        return {
            "action_type": self.action_type,
            "thought": self.thought,
            "tool_name": self.tool_name,
            "tool_arguments": dict(self.tool_arguments),
            "candidate_code": self.candidate_code,
            "oracle_code": self.oracle_code,
            "approach": self.approach,
            "time_complexity": self.time_complexity,
            "space_complexity": self.space_complexity,
            "final_code": self.final_code,
        }
