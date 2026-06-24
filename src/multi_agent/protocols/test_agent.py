from __future__ import annotations

from pydantic import ValidationError

from ..model import TestAgentGenerationPayload
from .errors import ProtocolValidationError
from .versioning import coerce_schema_version


def parse_test_agent_response(response: dict) -> TestAgentGenerationPayload:
    _ = coerce_schema_version(response)
    try:
        return TestAgentGenerationPayload.model_validate(response)
    except ValidationError as exc:
        raise ProtocolValidationError(f"TestAgent 响应格式错误: {exc}") from exc
