from __future__ import annotations

from typing import Any

from ..models import Problem, ScoreAgentResult
from ..protocols import parse_score_response
from ..prompts import SCORE_AGENT_SYSTEM_PROMPT, build_score_agent_user_prompt
from .base import BaseAgent


class ScoreAgent(BaseAgent):
    def score(self, problem: Problem, payload: dict[str, Any]) -> ScoreAgentResult:
        response = self.backend.chat_json(
            system_prompt=SCORE_AGENT_SYSTEM_PROMPT,
            user_prompt=build_score_agent_user_prompt(payload),
            temperature=self.temperature,
            metadata={
                "agent": "score_agent",
                "operation": "score",
                "problem_slug": problem.slug,
            },
        )
        return parse_score_response(response)
