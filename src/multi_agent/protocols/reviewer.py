from __future__ import annotations

from pydantic import ValidationError

from ..model import ReviewResult, TestGenerationRequest
from .errors import ProtocolSemanticError, ProtocolValidationError
from .versioning import coerce_schema_version


def parse_review_response(response: dict, default_action: str) -> ReviewResult:
    _ = coerce_schema_version(response)

    # 注入默认 next_action（Pydantic 模型的 validator 会处理非法值）
    if "next_action" not in response:
        response = {**response, "next_action": default_action}

    try:
        return ReviewResult.model_validate(response)
    except ValidationError as exc:
        raise ProtocolValidationError(f"Reviewer 响应格式错误: {exc}") from exc


def parse_test_request_response(
    response: dict,
    default_request: TestGenerationRequest,
) -> TestGenerationRequest:
    _ = coerce_schema_version(response)

    # 用默认值填充缺失字段
    merged = {
        "should_generate": response.get("should_generate", default_request.should_generate),
        "reason": response.get("reason", ""),
        "priority": response.get("priority", default_request.priority),
        "focus_categories": response.get("focus_categories", default_request.focus_categories),
        "max_cases": response.get("max_cases", default_request.max_cases),
        "seed": response.get("seed", default_request.seed),
        "max_generation_seconds": response.get("max_generation_seconds", default_request.max_generation_seconds),
    }

    try:
        return TestGenerationRequest.model_validate(merged)
    except ValidationError as exc:
        # 区分语义错误（枚举值非法）和结构错误（类型/缺失）
        error_str = str(exc)
        if "priority" in error_str and "low/medium/high" in error_str:
            raise ProtocolSemanticError(f"Reviewer priority 字段非法: {merged.get('priority')}") from exc
        raise ProtocolValidationError(f"Reviewer test request 响应格式错误: {exc}") from exc
