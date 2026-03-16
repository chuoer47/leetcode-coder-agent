from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class TestCaseResult:
    index: int
    passed: bool
    input: dict[str, Any]
    expected: Any
    actual: Any
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "passed": self.passed,
            "input": self.input,
            "expected": self.expected,
            "actual": self.actual,
            "error": self.error,
        }
