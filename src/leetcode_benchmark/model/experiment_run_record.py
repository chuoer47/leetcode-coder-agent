from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .agent_metrics import AgentMetrics
from .llm_metrics import LLMMetrics
from .local_eval_metrics import LocalEvalMetrics
from .online_submission_metrics import OnlineSubmissionMetrics


@dataclass(frozen=True)
class ExperimentRunRecord:
    schema_version: str
    experiment_id: str
    mode: str
    run_id: str
    problem_path: str
    slug: str
    title: str
    source_url: str
    difficulty: str
    topic_tags: list[str] = field(default_factory=list)
    backend: str = ""
    model: str = ""
    output_dir: str = ""
    started_at: str = ""
    finished_at: str = ""
    wall_clock_ms: float = 0.0
    llm_metrics: LLMMetrics = field(default_factory=LLMMetrics)
    local_eval: LocalEvalMetrics = field(default_factory=LocalEvalMetrics)
    online_submission: OnlineSubmissionMetrics = field(default_factory=OnlineSubmissionMetrics)
    agent_metrics: AgentMetrics | None = None
    baseline_notes: dict[str, Any] = field(default_factory=dict)
    artifacts: dict[str, Any] = field(default_factory=dict)
    error_type: str = ""
    error_message: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "experiment_id": self.experiment_id,
            "mode": self.mode,
            "run_id": self.run_id,
            "problem_path": self.problem_path,
            "slug": self.slug,
            "title": self.title,
            "source_url": self.source_url,
            "difficulty": self.difficulty,
            "topic_tags": list(self.topic_tags),
            "backend": self.backend,
            "model": self.model,
            "output_dir": self.output_dir,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "wall_clock_ms": round(float(self.wall_clock_ms), 2),
            "llm_metrics": self.llm_metrics.to_dict(),
            "local_eval": self.local_eval.to_dict(),
            "online_submission": self.online_submission.to_dict(),
            "agent_metrics": self.agent_metrics.to_dict() if self.agent_metrics is not None else None,
            "baseline_notes": dict(self.baseline_notes),
            "artifacts": dict(self.artifacts),
            "error_type": self.error_type,
            "error_message": self.error_message,
        }
