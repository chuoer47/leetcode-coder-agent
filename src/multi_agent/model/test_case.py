from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class TestCase:
    input: dict[str, Any]
    expected: Any
    unordered: bool = False

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TestCase":
        return cls(
            input=data["input"],
            expected=data["expected"],
            unordered=bool(data.get("unordered", False)),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "input": self.input,
            "expected": self.expected,
            "unordered": self.unordered,
        }
