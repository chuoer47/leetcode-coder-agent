from __future__ import annotations

from typing import Any

from leetcode_multi_agent.errors import LLMError
from leetcode_multi_agent.llm import BaseLLMBackend

from .errors import ProtocolParseError
from .model import ActionDecision, ReactTraceEntry, SingleAgentPolicy, StateName
from .prompts import build_state_react_user_prompt, load_prompt
from .protocol import parse_action_response


_STATE_PROMPT_KEYS: dict[StateName, str] = {
    "analyze": "state_analyze_system",
    "implement": "state_implement_system",
    "base_test": "state_base_test_system",
    "duel_generate": "state_duel_generate_system",
    "duel_validate": "state_duel_validate_system",
    "finalize": "state_finalize_system",
}


class ReActAgent:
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
        state_name: StateName,
        state_goal: str,
        state_exit_criteria: str,
        transition_options: list[StateName],
        state_metrics: dict[str, Any],
    ) -> ActionDecision:
        metadata = {
            "agent": "state-react",
            "operation": "decide",
            "state": state_name,
            "turn_index": turn_index,
            "problem_slug": str(problem.get("slug", "")),
        }
        if self.debug_tag:
            metadata["debug_tag"] = self.debug_tag

        prompt_key = _STATE_PROMPT_KEYS.get(state_name, "state_analyze_system")
        try:
            response = self.backend.chat_json(
                system_prompt=load_prompt(
                    prompt_key,
                    profile=self.prompt_profile,
                    config_path=self.prompt_config_path,
                ),
                user_prompt=build_state_react_user_prompt(
                    problem=problem,
                    retrieved_memories=retrieved_memories,
                    trace_tail=trace_tail,
                    turn_index=turn_index,
                    policy=policy,
                    available_tools=available_tools,
                    working_state=working_state,
                    state_name=state_name,
                    state_goal=state_goal,
                    state_exit_criteria=state_exit_criteria,
                    transition_options=transition_options,
                    state_metrics=state_metrics,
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
