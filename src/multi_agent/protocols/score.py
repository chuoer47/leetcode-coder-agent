from __future__ import annotations

from pydantic import ValidationError

from ..model import ScoreAgentResult, ScoreCard
from .errors import ProtocolValidationError
from .versioning import coerce_schema_version


def parse_score_response(response: dict) -> ScoreAgentResult:
    schema_version = coerce_schema_version(response)

    # 兼容多种 key 名：scores / scorecard / 顶层字段
    scores = response.get("scores") or response.get("scorecard")
    if not isinstance(scores, dict):
        score_keys = ("correctness", "efficiency", "robustness", "readability", "total")
        if any(k in response for k in score_keys):
            scores = {k: response[k] for k in score_keys if k in response}
        else:
            raise ProtocolValidationError("ScoreAgent scores 字段必须是对象")

    # 兼容缺少 total 的情况：从各维度计算
    if "total" not in scores:
        dims = [float(scores.get(k, 0)) for k in ("correctness", "efficiency", "robustness", "readability")]
        scores["total"] = sum(dims) / len(dims) if dims else 0

    rationale = response.get("rationale", {})
    if not isinstance(rationale, dict):
        raise ProtocolValidationError("ScoreAgent rationale 字段必须是对象")

    # 验证必需的分数字段
    for field_name in ("correctness", "efficiency", "robustness", "readability", "total"):
        if field_name not in scores:
            raise ProtocolValidationError(f"ScoreAgent 缺少分数字段: {field_name}")

    # 构建扁平化的 dict 供 Pydantic 验证
    flat = {
        "schema_version": schema_version,
        "confidence": response.get("confidence", 0),
        "rationale": {str(k): str(v) for k, v in rationale.items()},
        "scorecard": {
            "correctness": scores.get("correctness", 0),
            "efficiency": scores.get("efficiency", 0),
            "robustness": scores.get("robustness", 0),
            "readability": scores.get("readability", 0),
            "total": scores.get("total", 0),
            "mistake_tags": [],
        },
        "source": "agent",
    }

    try:
        return ScoreAgentResult.model_validate(flat)
    except ValidationError as exc:
        raise ProtocolValidationError(f"ScoreAgent 响应格式错误: {exc}") from exc
