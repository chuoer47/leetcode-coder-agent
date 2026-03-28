from __future__ import annotations

from dataclasses import dataclass


@dataclass
class SolutionDraft:
    approach: str
    time_complexity: str
    space_complexity: str
    code: str
    solver_profile: str = "baseline"

    def to_dict(self) -> dict[str, str]:
        return {
            "approach": self.approach,
            "time_complexity": self.time_complexity,
            "space_complexity": self.space_complexity,
            "code": self.code,
            "solver_profile": self.solver_profile,
        }
