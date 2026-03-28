from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ExperimentSummary:
    schema_version: str
    experiment_id: str
    mode: str
    total_runs: int
    accepted_count: int
    accepted_rate: float
    finished_submission_count: int
    attempted_submission_count: int
    avg_wall_clock_ms: float
    avg_total_tokens: float | None
    avg_llm_duration_ms: float
    avg_local_pass_ratio: float
    failure_type_distribution: dict[str, int] = field(default_factory=dict)
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "experiment_id": self.experiment_id,
            "mode": self.mode,
            "total_runs": self.total_runs,
            "accepted_count": self.accepted_count,
            "accepted_rate": round(float(self.accepted_rate), 4),
            "finished_submission_count": self.finished_submission_count,
            "attempted_submission_count": self.attempted_submission_count,
            "avg_wall_clock_ms": round(float(self.avg_wall_clock_ms), 2),
            "avg_total_tokens": round(float(self.avg_total_tokens), 2) if self.avg_total_tokens is not None else None,
            "avg_llm_duration_ms": round(float(self.avg_llm_duration_ms), 2),
            "avg_local_pass_ratio": round(float(self.avg_local_pass_ratio), 4),
            "failure_type_distribution": dict(self.failure_type_distribution),
            "extra": dict(self.extra),
        }
