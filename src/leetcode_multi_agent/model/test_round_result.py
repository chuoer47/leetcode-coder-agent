from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .generated_test_bundle import GeneratedTestBundle
from .review_result import ReviewResult
from .run_result import RunResult
from .test_generation_request import TestGenerationRequest


@dataclass
class TestRoundResult:
    round_index: int
    request: TestGenerationRequest
    bundle: GeneratedTestBundle
    run_result: RunResult
    review_after: ReviewResult

    def to_dict(self) -> dict[str, Any]:
        return {
            "round_index": self.round_index,
            "request": self.request.to_dict(),
            "bundle": self.bundle.to_dict(),
            "run_result": self.run_result.to_dict(),
            "review_after": self.review_after.to_dict(),
        }
