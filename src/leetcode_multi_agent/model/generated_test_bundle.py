from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .test_case import TestCase


@dataclass
class GeneratedTestBundle:
    schema_version: str
    test_plan: dict[str, Any]
    generator_script: str
    tests: list[TestCase] = field(default_factory=list)
    script_path: str = ""
    dataset_path: str = ""
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "test_plan": self.test_plan,
            "script_path": self.script_path,
            "dataset_path": self.dataset_path,
            "tests_count": len(self.tests),
            "warnings": self.warnings,
        }
