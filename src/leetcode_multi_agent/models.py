from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


def _round2(value: float) -> float:
    return round(float(value), 2)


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
class RetrievedMemory:
    memory_id: int
    slug: str
    title: str
    score: float
    template_card: str
    reflection: str
    mistake_patterns: list[str] = field(default_factory=list)
    trigger_signals: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)

    def to_prompt_payload(self) -> dict[str, Any]:
        return {
            "memory_id": self.memory_id,
            "slug": self.slug,
            "title": self.title,
            "score": _round2(self.score),
            "template_card": self.template_card,
            "reflection": self.reflection,
            "mistake_patterns": self.mistake_patterns,
            "trigger_signals": self.trigger_signals,
            "keywords": self.keywords,
        }


@dataclass
class SolutionDraft:
    approach: str
    time_complexity: str
    space_complexity: str
    code: str
    solver_profile: str = "baseline"

    def to_dict(self) -> dict[str, Any]:
        return {
            "approach": self.approach,
            "time_complexity": self.time_complexity,
            "space_complexity": self.space_complexity,
            "code": self.code,
            "solver_profile": self.solver_profile,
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
    def pass_ratio(self) -> float:
        if self.total == 0:
            return 0.0
        return self.passed_count / self.total

    @property
    def all_passed(self) -> bool:
        return self.total > 0 and self.passed_count == self.total

    def to_dict(self) -> dict[str, Any]:
        return {
            "runtime_error": self.runtime_error,
            "total": self.total,
            "passed_count": self.passed_count,
            "failed_count": self.failed_count,
            "pass_ratio": _round2(self.pass_ratio),
            "all_passed": self.all_passed,
            "results": [item.to_dict() for item in self.results],
        }


@dataclass
class ReviewResult:
    decision: str
    rationale: str
    issues: list[str]
    improved_code: str | None = None
    risk_level: str = "medium"
    risk_score: float = 50.0
    risk_tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "decision": self.decision,
            "rationale": self.rationale,
            "issues": self.issues,
            "improved_code": self.improved_code,
            "risk_level": self.risk_level,
            "risk_score": _round2(self.risk_score),
            "risk_tags": self.risk_tags,
        }


@dataclass
class NoteResult:
    markdown: str
    template_card: str
    reflection: str
    mistake_patterns: list[str] = field(default_factory=list)
    trigger_signals: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "template_card": self.template_card,
            "reflection": self.reflection,
            "mistake_patterns": self.mistake_patterns,
            "trigger_signals": self.trigger_signals,
        }


@dataclass
class ScoreCard:
    correctness: float
    efficiency: float
    robustness: float
    readability: float
    total: float
    mistake_tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "correctness": _round2(self.correctness),
            "efficiency": _round2(self.efficiency),
            "robustness": _round2(self.robustness),
            "readability": _round2(self.readability),
            "total": _round2(self.total),
            "mistake_tags": self.mistake_tags,
        }


@dataclass
class VoteResult:
    correctness_score: float
    complexity_score: float
    reviewer_risk_score: float
    concise_score: float
    stability_score: float
    total_score: float
    tie_break_pass_count: int
    tie_break_efficiency: float
    tie_break_code_len: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "correctness_score": _round2(self.correctness_score),
            "complexity_score": _round2(self.complexity_score),
            "reviewer_risk_score": _round2(self.reviewer_risk_score),
            "concise_score": _round2(self.concise_score),
            "stability_score": _round2(self.stability_score),
            "total_score": _round2(self.total_score),
            "tie_break_pass_count": self.tie_break_pass_count,
            "tie_break_efficiency": _round2(self.tie_break_efficiency),
            "tie_break_code_len": self.tie_break_code_len,
        }


@dataclass
class CandidateResult:
    solver_id: str
    solver_profile: str
    draft: SolutionDraft
    solver_run: RunResult
    review: ReviewResult
    final_run: RunResult
    final_code: str
    scorecard: ScoreCard
    vote: VoteResult
    warnings: list[str] = field(default_factory=list)

    @property
    def is_perfect(self) -> bool:
        return self.final_run.all_passed

    def to_dict(self) -> dict[str, Any]:
        return {
            "solver_id": self.solver_id,
            "solver_profile": self.solver_profile,
            "draft": self.draft.to_dict(),
            "solver_run": self.solver_run.to_dict(),
            "review": self.review.to_dict(),
            "final_run": self.final_run.to_dict(),
            "final_code": self.final_code,
            "scorecard": self.scorecard.to_dict(),
            "vote": self.vote.to_dict(),
            "warnings": self.warnings,
        }
