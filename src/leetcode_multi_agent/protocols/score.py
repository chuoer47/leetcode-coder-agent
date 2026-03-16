from __future__ import annotations

from ..models import ScoreAgentResult, ScoreCard
from .errors import ProtocolValidationError
from .versioning import coerce_schema_version


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def parse_score_response(response: dict) -> ScoreAgentResult:
    schema_version = coerce_schema_version(response)

    scores = response.get("scores")
    if not isinstance(scores, dict):
        raise ProtocolValidationError("ScoreAgent scores 字段必须是对象")

    confidence = float(response.get("confidence"))
    confidence = _clamp(confidence, 0.0, 1.0)

    rationale = response.get("rationale", {})
    if not isinstance(rationale, dict):
        raise ProtocolValidationError("ScoreAgent rationale 字段必须是对象")

    def pick(name: str) -> float:
        if name not in scores:
            raise ProtocolValidationError(f"ScoreAgent 缺少分数字段: {name}")
        return _clamp(float(scores[name]))

    return ScoreAgentResult(
        confidence=confidence,
        rationale={str(k): str(v) for k, v in rationale.items()},
        scorecard=ScoreCard(
            correctness=pick("correctness"),
            efficiency=pick("efficiency"),
            robustness=pick("robustness"),
            readability=pick("readability"),
            total=pick("total"),
            mistake_tags=[],
        ),
        source="agent",
        schema_version=schema_version,
    )
