from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class ReassessFailedCaseSummary:
    index: int
    error_type: str
    message: str
    input_summary: str
    expected_summary: str
    actual_summary: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "error_type": self.error_type,
            "message": self.message,
            "input_summary": self.input_summary,
            "expected_summary": self.expected_summary,
            "actual_summary": self.actual_summary,
        }
