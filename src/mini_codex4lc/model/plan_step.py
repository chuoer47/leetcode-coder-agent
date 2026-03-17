from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PlanStep:
    step_id: str
    goal: str
    exit_condition: str

    def to_dict(self) -> dict[str, str]:
        return {
            "step_id": self.step_id,
            "goal": self.goal,
            "exit_condition": self.exit_condition,
        }
