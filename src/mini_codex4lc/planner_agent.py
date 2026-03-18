from __future__ import annotations

from typing import Any

from leetcode_multi_agent.llm import BaseLLMBackend

from .model import PlanResult, SingleAgentPolicy
from .prompts import build_planner_user_prompt, load_prompt
from .protocol import parse_plan_response


class PlannerAgent:
    def __init__(
        self,
        backend: BaseLLMBackend,
        temperature: float = 0.2,
        prompt_profile: str | None = None,
        prompt_config_path: str | None = None,
        debug_tag: str = "",
    ) -> None:
        self.backend = backend
        self.temperature = temperature
        self.prompt_profile = prompt_profile
        self.prompt_config_path = prompt_config_path
        self.debug_tag = debug_tag.strip()

    def plan(
        self,
        problem: dict[str, Any],
        retrieved_memories: list[dict[str, Any]],
        policy: SingleAgentPolicy,
    ) -> PlanResult:
        metadata = {
            "agent": "planner",
            "operation": "plan",
            "problem_slug": str(problem.get("slug", "")),
        }
        if self.debug_tag:
            metadata["debug_tag"] = self.debug_tag

        response = self.backend.chat_json(
            system_prompt=load_prompt(
                "planner_system",
                profile=self.prompt_profile,
                config_path=self.prompt_config_path,
            ),
            user_prompt=build_planner_user_prompt(
                problem=problem,
                retrieved_memories=retrieved_memories,
                policy=policy,
            ),
            temperature=self.temperature,
            metadata=metadata,
        )
        return parse_plan_response(response)
