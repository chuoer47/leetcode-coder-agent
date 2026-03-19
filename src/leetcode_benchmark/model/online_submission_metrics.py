from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class OnlineSubmissionMetrics:
    attempted: bool = False
    prepared: bool = False
    waited_seconds: float = 0.0
    submission_id: str = ""
    poll_count: int = 0
    finished: bool = False
    state: str = ""
    status_msg: str = ""
    compare_result: str = ""
    accepted: bool = False
    status_runtime: str = ""
    status_memory: str = ""
    prepare_error_type: str = ""
    prepare_error_message: str = ""
    submit_error_type: str = ""
    submit_error_message: str = ""
    poll_error_type: str = ""
    poll_error_message: str = ""
    raw_prepare: dict[str, Any] = field(default_factory=dict)
    raw_submit: dict[str, Any] = field(default_factory=dict)
    raw_status_history: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "attempted": self.attempted,
            "prepared": self.prepared,
            "waited_seconds": round(float(self.waited_seconds), 2),
            "submission_id": self.submission_id,
            "poll_count": self.poll_count,
            "finished": self.finished,
            "state": self.state,
            "status_msg": self.status_msg,
            "compare_result": self.compare_result,
            "accepted": self.accepted,
            "status_runtime": self.status_runtime,
            "status_memory": self.status_memory,
            "prepare_error_type": self.prepare_error_type,
            "prepare_error_message": self.prepare_error_message,
            "submit_error_type": self.submit_error_type,
            "submit_error_message": self.submit_error_message,
            "poll_error_type": self.poll_error_type,
            "poll_error_message": self.poll_error_message,
            "raw_prepare": dict(self.raw_prepare),
            "raw_submit": dict(self.raw_submit),
            "raw_status_history": list(self.raw_status_history),
        }
