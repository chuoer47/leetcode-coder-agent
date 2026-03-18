from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class DuelCaseGenerationResult:
    cases: list[dict[str, Any]]
    seed: int
    source_count: int
    generated_count: int
    truncated: bool
    strategy: str = "mutate_v1"
    categories: dict[str, int] | None = None
    artifact_path: str = ""
    artifact_format: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "cases": self.cases,
            "seed": self.seed,
            "source_count": self.source_count,
            "generated_count": self.generated_count,
            "truncated": self.truncated,
            "strategy": self.strategy,
            "categories": dict(self.categories or {}),
            "artifact_path": self.artifact_path,
            "artifact_format": self.artifact_format,
        }
