from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TestAgentGenerationPayload:
    schema_version: str
    test_plan: dict
    generator_script: str
