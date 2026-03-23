from __future__ import annotations

from typing import Any

from leetcode_multi_agent.errors import LLMError
from leetcode_multi_agent.llm import BaseLLMBackend

from .errors import ProtocolParseError
from .model import ActionDecision, ReactTraceEntry, SingleAgentPolicy
from .prompts import build_react_loop_system_prompt, build_react_loop_user_prompt
from .protocol import parse_action_response


class ReActLoopAgent:
    def __init__(
        self,
        backend: BaseLLMBackend,
        *,
        temperature: float = 0.2,
        prompt_profile: str | None = None,
        prompt_config_path: str | None = None,
        debug_tag: str = "",
    ) -> None:
        self.backend = backend
        self.temperature = float(temperature)
        self.prompt_profile = prompt_profile
        self.prompt_config_path = prompt_config_path
        self.debug_tag = debug_tag.strip()

    def decide(
        self,
        *,
        problem: dict[str, Any],
        retrieved_memories: list[dict[str, Any]],
        trace_tail: list[ReactTraceEntry],
        turn_index: int,
        policy: SingleAgentPolicy,
        available_tools: list[dict[str, Any]],
        working_state: dict[str, Any],
        loop_metrics: dict[str, Any],
    ) -> ActionDecision:
        metadata = {
            "agent": "react-loop",
            "operation": "decide",
            "turn_index": turn_index,
            "problem_slug": str(problem.get("slug", "")),
        }
        if self.debug_tag:
            metadata["debug_tag"] = self.debug_tag

        try:
            response = self.backend.chat_json(
                system_prompt=build_react_loop_system_prompt(
                    available_tools=available_tools,
                    profile=self.prompt_profile,
                    config_path=self.prompt_config_path,
                ),
                user_prompt=build_react_loop_user_prompt(
                    problem=problem,
                    retrieved_memories=retrieved_memories,
                    trace_tail=trace_tail,
                    turn_index=turn_index,
                    policy=policy,
                    available_tools=available_tools,
                    working_state=working_state,
                    loop_metrics=loop_metrics,
                ),
                temperature=self.temperature,
                metadata=metadata,
            )
        except LLMError as exc:
            # 对“JSON 解析失败”做协议级容错，让运行时按 protocol_error 重试，而不是整次中断。
            if "Failed to parse model JSON output" in str(exc):
                raise ProtocolParseError(str(exc)) from exc
            raise
        return parse_action_response(response)
