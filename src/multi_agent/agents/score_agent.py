from __future__ import annotations

from ..model import Problem, ScoreAgentContext, ScoreAgentResult
from ..protocols import parse_score_response
from ..prompts import build_score_agent_user_prompt, load_prompt_with_schema as load_prompt
from .base import BaseAgent


class ScoreAgent(BaseAgent):
    def score(self, problem: Problem, payload: ScoreAgentContext) -> ScoreAgentResult:
        response = self.backend.chat_json(
            system_prompt=load_prompt("score_agent_system"),
            user_prompt=build_score_agent_user_prompt(payload.to_dict()),
            temperature=self.temperature,
            metadata={
                "agent": "score_agent",
                "operation": "score",
                "problem_slug": problem.slug,
            },
        )
        return parse_score_response(response)
