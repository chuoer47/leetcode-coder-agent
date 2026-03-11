from __future__ import annotations

import re
from typing import Any

from ..models import Problem, ScoreAgentResult, ScoreCard
from ..prompts import SCORE_AGENT_SYSTEM_PROMPT, build_score_agent_user_prompt
from ..scoring import complexity_to_score
from .base import BaseAgent


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


class ScoreAgent(BaseAgent):
    def score(self, problem: Problem, payload: dict[str, Any]) -> ScoreAgentResult:
        if self.is_stub:
            return self._score_stub(problem, payload)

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
        return self._normalize(response, fallback=self._score_stub(problem, payload))

    def _normalize(self, response: dict, fallback: ScoreAgentResult) -> ScoreAgentResult:
        scores = response.get("scores", {})
        if not isinstance(scores, dict):
            return fallback

        try:
            confidence = float(response.get("confidence", fallback.confidence))
        except Exception:
            confidence = fallback.confidence
        confidence = _clamp(confidence, 0.0, 1.0)

        def pick(name: str, default: float) -> float:
            try:
                return _clamp(float(scores.get(name, default)))
            except Exception:
                return default

        correctness = pick("correctness", fallback.scorecard.correctness)
        efficiency = pick("efficiency", fallback.scorecard.efficiency)
        robustness = pick("robustness", fallback.scorecard.robustness)
        readability = pick("readability", fallback.scorecard.readability)
        total = pick("total", correctness * 0.35 + efficiency * 0.25 + robustness * 0.25 + readability * 0.15)

        rationale = response.get("rationale", {})
        if not isinstance(rationale, dict):
            rationale = {}

        return ScoreAgentResult(
            confidence=confidence,
            rationale={str(k): str(v) for k, v in rationale.items()},
            scorecard=ScoreCard(
                correctness=correctness,
                efficiency=efficiency,
                robustness=robustness,
                readability=readability,
                total=total,
                mistake_tags=fallback.scorecard.mistake_tags,
            ),
            source="agent",
        )

    def _infer_n_scale(self, constraints: list[str]) -> int | None:
        max_n: int | None = None
        for line in constraints:
            text = line.lower().replace(" ", "")
            if "n<=" not in text and "length<=" not in text and "nums.length<=" not in text:
                continue

            # 处理如 10^4
            m_pow = re.search(r"10\^(\d+)", text)
            if m_pow:
                try:
                    value = 10 ** int(m_pow.group(1))
                except Exception:
                    value = None
            else:
                m_int = re.findall(r"\d+", text)
                value = int(m_int[-1]) if m_int else None

            if value is None:
                continue
            if max_n is None or value > max_n:
                max_n = value

        return max_n

    def _score_stub(self, problem: Problem, payload: dict[str, Any]) -> ScoreAgentResult:
        complexity_text = str(payload.get("time_complexity", ""))
        base_pass_ratio = float(payload.get("base_pass_ratio", 0.0))
        ext_pass_ratio = float(payload.get("ext_pass_ratio", base_pass_ratio))
        risk_score = float(payload.get("risk_score", 50.0))
        readability_hint = float(payload.get("readability_hint", 85.0))

        n_scale = self._infer_n_scale(problem.constraints)
        base_efficiency = complexity_to_score(complexity_text)

        # 核心上下文规则：小规模约束对高复杂度容忍更高。
        if n_scale is not None and n_scale <= 1000 and base_efficiency <= 65:
            base_efficiency += 18
        elif n_scale is not None and n_scale <= 5000 and base_efficiency <= 65:
            base_efficiency += 10
        elif n_scale is not None and n_scale >= 100000 and base_efficiency <= 65:
            base_efficiency -= 20
        elif n_scale is not None and n_scale >= 100000 and base_efficiency <= 78:
            base_efficiency -= 8

        correctness = _clamp((base_pass_ratio * 0.65 + ext_pass_ratio * 0.35) * 100)
        efficiency = _clamp(base_efficiency)
        robustness = _clamp((100 - risk_score) * 0.6 + ext_pass_ratio * 100 * 0.4)
        readability = _clamp(readability_hint)
        total = _clamp(correctness * 0.35 + efficiency * 0.25 + robustness * 0.25 + readability * 0.15)

        rationale = {
            "correctness": f"基础通过率={base_pass_ratio:.2f}，扩展通过率={ext_pass_ratio:.2f}",
            "efficiency": (
                f"复杂度声明={complexity_text}，约束规模上限={n_scale if n_scale is not None else 'unknown'}，"
                "已按规模做上下文调整"
            ),
            "robustness": f"审查风险分={risk_score:.1f}，结合扩展测试稳定性计算",
        }

        return ScoreAgentResult(
            confidence=0.8,
            rationale=rationale,
            scorecard=ScoreCard(
                correctness=correctness,
                efficiency=efficiency,
                robustness=robustness,
                readability=readability,
                total=total,
                mistake_tags=[],
            ),
            source="stub-agent",
        )
