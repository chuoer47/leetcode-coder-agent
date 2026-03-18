from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class DuelMismatch:
    index: int
    input: dict[str, Any]
    error_type: str
    message: str
    candidate_output: Any = None
    oracle_output: Any = None
    candidate_error: str = ""
    oracle_error: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "input": self.input,
            "error_type": self.error_type,
            "message": self.message,
            "candidate_output": self.candidate_output,
            "oracle_output": self.oracle_output,
            "candidate_error": self.candidate_error,
            "oracle_error": self.oracle_error,
        }
