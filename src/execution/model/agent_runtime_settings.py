from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class AgentRuntimeSettings:
    timeout_seconds: float = 8.0
    max_test_rounds: int = 2
    generated_test_max_cases: int = 200
    generated_test_seed: int = 42
    generated_test_timeout_seconds: float = 12.0

    @classmethod
    def from_settings(cls, settings: Any) -> "AgentRuntimeSettings":
        return cls(
            timeout_seconds=float(getattr(settings, "timeout_seconds", 8.0)),
            max_test_rounds=int(getattr(settings, "max_test_rounds", 2)),
            generated_test_max_cases=int(getattr(settings, "generated_test_max_cases", 200)),
            generated_test_seed=int(getattr(settings, "generated_test_seed", 42)),
            generated_test_timeout_seconds=float(getattr(settings, "generated_test_timeout_seconds", 12.0)),
        )
