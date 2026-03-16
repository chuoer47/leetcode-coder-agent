from __future__ import annotations

from dataclasses import dataclass

from .errors import ProtocolValidationError
from .versioning import coerce_schema_version


@dataclass(frozen=True)
class TestAgentGenerationPayload:
    schema_version: str
    test_plan: dict
    generator_script: str


def parse_test_agent_response(response: dict) -> TestAgentGenerationPayload:
    schema_version = coerce_schema_version(response)
    test_plan = response.get("test_plan", {})
    if not isinstance(test_plan, dict):
        raise ProtocolValidationError("TestAgent test_plan 字段必须是对象")
    script = str(response.get("generator_script", "")).strip()
    if not script:
        raise ProtocolValidationError("TestAgent 未返回 generator_script")
    return TestAgentGenerationPayload(
        schema_version=schema_version,
        test_plan=test_plan,
        generator_script=script,
    )
