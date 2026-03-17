from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .reassess_failed_case_summary import ReassessFailedCaseSummary


@dataclass
class ReassessRunSummary:
    total: int
    passed_count: int
    failed_count: int
    pass_ratio: float
    elapsed_ms: float
    runtime_error_type: str
    runtime_error: str
    failed_samples_total: int
    failed_samples_included: int
    failed_samples: list[ReassessFailedCaseSummary] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "total": self.total,
            "passed_count": self.passed_count,
            "failed_count": self.failed_count,
            "pass_ratio": round(float(self.pass_ratio), 4),
            "elapsed_ms": round(float(self.elapsed_ms), 2),
            "runtime_error_type": self.runtime_error_type,
            "runtime_error": self.runtime_error,
            "failed_samples_total": self.failed_samples_total,
            "failed_samples_included": self.failed_samples_included,
            "failed_samples": [item.to_dict() for item in self.failed_samples],
        }
