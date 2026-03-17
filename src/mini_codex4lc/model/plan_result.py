from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .plan_step import PlanStep


@dataclass(frozen=True)
class PlanResult:
    objective: str
    done_definition: str
    steps: list[PlanStep] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "objective": self.objective,
            "done_definition": self.done_definition,
            "steps": [item.to_dict() for item in self.steps],
        }
