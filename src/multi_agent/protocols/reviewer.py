from __future__ import annotations

from ..model import ReviewResult, TestGenerationRequest
from .errors import ProtocolSemanticError, ProtocolValidationError
from .versioning import coerce_schema_version


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _normalize_risk_level(raw_value: object, risk_score: float) -> str:
    value = str(raw_value).strip().lower()
    if value in {"low", "medium", "high"}:
        return value
    if risk_score >= 70:
        return "high"
    if risk_score <= 30:
        return "low"
    return "medium"


def parse_review_response(response: dict, default_action: str) -> ReviewResult:
    _ = coerce_schema_version(response)

    decision = str(response.get("decision", "")).strip().lower()
    if decision not in {"accept", "revise"}:
        raise ProtocolSemanticError(f"Reviewer 决策字段非法: {decision!r}")

    rationale = str(response.get("rationale", "")).strip()
    if not rationale:
        raise ProtocolValidationError("Reviewer 返回空 rationale")

    issues_raw = response.get("issues", [])
    if not isinstance(issues_raw, list):
        raise ProtocolValidationError("Reviewer issues 字段必须是数组")
    issues = [str(item) for item in issues_raw]

    improved_code = response.get("improved_code")
    if improved_code is not None:
        improved_code = str(improved_code)

    risk_score = float(response.get("risk_score", 50.0))
    risk_score = _clamp(risk_score, 0.0, 100.0)
    risk_level = _normalize_risk_level(response.get("risk_level", ""), risk_score=risk_score)

    risk_tags_raw = response.get("risk_tags", [])
    if not isinstance(risk_tags_raw, list):
        raise ProtocolValidationError("Reviewer risk_tags 字段必须是数组")
    risk_tags = [str(item) for item in risk_tags_raw]

    next_action = str(response.get("next_action", default_action)).strip().lower()
    if next_action not in {"stop", "retest"}:
        raise ProtocolSemanticError(f"Reviewer next_action 字段非法: {next_action!r}")

    return ReviewResult(
        decision=decision,
        rationale=rationale,
        issues=issues,
        improved_code=improved_code,
        risk_level=risk_level,
        risk_score=risk_score,
        risk_tags=risk_tags,
        next_action=next_action,
    )


def parse_test_request_response(
    response: dict,
    default_request: TestGenerationRequest,
) -> TestGenerationRequest:
    _ = coerce_schema_version(response)

    should_generate = bool(response.get("should_generate", default_request.should_generate))
    reason = str(response.get("reason", "")).strip()
    if not reason:
        raise ProtocolValidationError("Reviewer test request 返回空 reason")

    priority = str(response.get("priority", default_request.priority)).strip().lower()
    if priority not in {"low", "medium", "high"}:
        raise ProtocolSemanticError(f"Reviewer priority 字段非法: {priority!r}")

    focus_raw = response.get("focus_categories", default_request.focus_categories)
    if not isinstance(focus_raw, list):
        raise ProtocolValidationError("Reviewer focus_categories 字段必须是数组")
    focus = [str(item).strip().lower() for item in focus_raw if str(item).strip()]
    if not focus:
        raise ProtocolValidationError("Reviewer focus_categories 不能为空")

    max_cases = int(response.get("max_cases", default_request.max_cases))
    seed = int(response.get("seed", default_request.seed))
    max_generation_seconds = float(response.get("max_generation_seconds", default_request.max_generation_seconds))

    return TestGenerationRequest(
        should_generate=should_generate,
        reason=reason,
        priority=priority,
        focus_categories=focus,
        max_cases=max(1, max_cases),
        seed=seed,
        max_generation_seconds=max(1.0, max_generation_seconds),
    )
