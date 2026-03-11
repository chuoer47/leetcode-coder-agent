from __future__ import annotations

from typing import Any

from ..models import Problem, ScoreAgentResult, ScoreCard
from ..prompts import SCORE_AGENT_SYSTEM_PROMPT, build_score_agent_user_prompt
from .base import BaseAgent


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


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
        return self._normalize(response)

    def _normalize(self, response: dict) -> ScoreAgentResult:
        scores = response.get("scores")
        if not isinstance(scores, dict):
            raise ValueError("ScoreAgent scores 字段必须是对象")

        confidence = float(response.get("confidence"))
        confidence = _clamp(confidence, 0.0, 1.0)

        rationale = response.get("rationale", {})
        if not isinstance(rationale, dict):
            raise ValueError("ScoreAgent rationale 字段必须是对象")

        def pick(name: str) -> float:
            if name not in scores:
                raise ValueError(f"ScoreAgent 缺少分数字段: {name}")
            return _clamp(float(scores[name]))

        correctness = pick("correctness")
        efficiency = pick("efficiency")
        robustness = pick("robustness")
        readability = pick("readability")
        total = pick("total")

        return ScoreAgentResult(
            confidence=confidence,
            rationale={str(k): str(v) for k, v in rationale.items()},
            scorecard=ScoreCard(
                correctness=correctness,
                efficiency=efficiency,
                robustness=robustness,
                readability=readability,
                total=total,
                mistake_tags=[],
            ),
            source="agent",
        )
