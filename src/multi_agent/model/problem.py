from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .test_case import TestCase


@dataclass
class Problem:
    slug: str
    title: str
    description: str
    function_name: str
    signature: str
    constraints: list[str] = field(default_factory=list)
    tests: list[TestCase] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Problem":
        tests = [TestCase.from_dict(item) for item in data.get("tests", [])]
        return cls(
            slug=data["slug"],
            title=data["title"],
            description=data["description"],
            function_name=data["function_name"],
            signature=data["signature"],
            constraints=data.get("constraints", []),
            tests=tests,
        )

    @classmethod
    def from_file(cls, file_path: Path) -> "Problem":
        with file_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        return cls.from_dict(data)

    def to_prompt_payload(self) -> dict[str, Any]:
        return {
            "slug": self.slug,
            "title": self.title,
            "description": self.description,
            "function_name": self.function_name,
            "signature": self.signature,
            "constraints": self.constraints,
            "tests": [item.to_dict() for item in self.tests],
        }
