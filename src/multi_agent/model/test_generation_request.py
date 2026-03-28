from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ._helpers import round2


@dataclass
class TestGenerationRequest:
    should_generate: bool
    reason: str
    priority: str = "medium"
    focus_categories: list[str] = field(default_factory=list)
    max_cases: int = 200
    seed: int = 42
    max_generation_seconds: float = 10.0
    schema_version: str = "v1"

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "should_generate": self.should_generate,
            "reason": self.reason,
            "priority": self.priority,
            "focus_categories": self.focus_categories,
            "max_cases": self.max_cases,
            "seed": self.seed,
            "max_generation_seconds": round2(self.max_generation_seconds),
        }
