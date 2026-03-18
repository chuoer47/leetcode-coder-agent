from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .duel_mismatch import DuelMismatch


@dataclass
class DuelRunResult:
    total: int
    passed: int
    failed: int
    pass_ratio: float
    elapsed_ms: float
    all_passed: bool
    mismatch_total: int
    mismatches: list[DuelMismatch]
    runtime_error: str = ""
    runtime_error_type: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "total": self.total,
            "passed": self.passed,
            "failed": self.failed,
            "pass_ratio": self.pass_ratio,
            "elapsed_ms": self.elapsed_ms,
            "all_passed": self.all_passed,
            "mismatch_total": self.mismatch_total,
            "mismatches": [item.to_dict() for item in self.mismatches],
            "runtime_error": self.runtime_error,
            "runtime_error_type": self.runtime_error_type,
        }
