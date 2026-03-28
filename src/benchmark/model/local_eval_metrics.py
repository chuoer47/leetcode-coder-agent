from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class LocalEvalMetrics:
    total_tests: int = 0
    passed_tests: int = 0
    failed_tests: int = 0
    pass_ratio: float = 0.0
    elapsed_ms: float = 0.0
    all_passed: bool = False
    runtime_error_type: str = ""
    runtime_error: str = ""
    failed_samples: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_tests": self.total_tests,
            "passed_tests": self.passed_tests,
            "failed_tests": self.failed_tests,
            "pass_ratio": round(float(self.pass_ratio), 4),
            "elapsed_ms": round(float(self.elapsed_ms), 2),
            "all_passed": self.all_passed,
            "runtime_error_type": self.runtime_error_type,
            "runtime_error": self.runtime_error,
            "failed_samples": list(self.failed_samples),
        }
