from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ._helpers import round2
from .test_case_result import TestCaseResult


@dataclass
class RunResult:
    results: list[TestCaseResult]
    runtime_error: str = ""
    runtime_error_type: str = ""
    elapsed_ms: float = 0.0

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def passed_count(self) -> int:
        return sum(1 for item in self.results if item.passed)

    @property
    def failed_count(self) -> int:
        return self.total - self.passed_count

    @property
    def pass_ratio(self) -> float:
        if self.total == 0:
            return 0.0
        return self.passed_count / self.total

    @property
    def all_passed(self) -> bool:
        return self.total > 0 and self.passed_count == self.total

    def to_dict(self) -> dict[str, Any]:
        return {
            "runtime_error": self.runtime_error,
            "runtime_error_type": self.runtime_error_type,
            "elapsed_ms": round2(self.elapsed_ms),
            "total": self.total,
            "passed_count": self.passed_count,
            "failed_count": self.failed_count,
            "pass_ratio": round2(self.pass_ratio),
            "all_passed": self.all_passed,
            "results": [item.to_dict() for item in self.results],
        }
