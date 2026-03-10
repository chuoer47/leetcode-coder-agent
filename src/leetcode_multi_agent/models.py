from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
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


@dataclass
class SolutionDraft:
    approach: str
    time_complexity: str
    space_complexity: str
    code: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "approach": self.approach,
            "time_complexity": self.time_complexity,
            "space_complexity": self.space_complexity,
            "code": self.code,
        }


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


@dataclass
class RunResult:
    results: list[TestCaseResult]
    runtime_error: str = ""

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def passed_count(self) -> int:
        return sum(1 for item in self.results if item.passed)

    @property
    def failed_count(self) -> int:
        return self.total - self.passed_count

    @property
    def all_passed(self) -> bool:
        return self.total > 0 and self.passed_count == self.total

    def to_dict(self) -> dict[str, Any]:
        return {
            "runtime_error": self.runtime_error,
            "total": self.total,
            "passed_count": self.passed_count,
            "failed_count": self.failed_count,
            "all_passed": self.all_passed,
            "results": [item.to_dict() for item in self.results],
        }


@dataclass
class ReviewResult:
    decision: str
    rationale: str
    issues: list[str]
    improved_code: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "decision": self.decision,
            "rationale": self.rationale,
            "issues": self.issues,
            "improved_code": self.improved_code,
        }
