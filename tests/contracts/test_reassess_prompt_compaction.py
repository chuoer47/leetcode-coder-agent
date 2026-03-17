from __future__ import annotations

import json

from leetcode_multi_agent.model import Problem, ReviewResult, RunResult, SolutionDraft, TestCase, TestCaseResult, TestGenerationRequest
from leetcode_multi_agent.prompts import build_reviewer_reassess_prompt


def _problem() -> Problem:
    return Problem(
        slug="largest-submatrix-with-rearrangements",
        title="重新排列后的最大子矩阵",
        description="desc",
        function_name="largestSubmatrix",
        signature="def largestSubmatrix(matrix: list[list[int]]) -> int:",
        constraints=["m,n <= 10^5"],
        tests=[TestCase(input={"matrix": [[1, 0], [1, 1]]}, expected=2)],
    )


def _draft() -> SolutionDraft:
    return SolutionDraft(
        approach="sort heights",
        time_complexity="O(m*n*log n)",
        space_complexity="O(n)",
        code="def largestSubmatrix(matrix):\n    return 0\n",
        solver_profile="baseline",
    )


def _review() -> ReviewResult:
    return ReviewResult(
        decision="accept",
        rationale="ok",
        issues=[],
        improved_code=None,
        risk_level="medium",
        risk_score=40,
        risk_tags=["ext"],
        next_action="retest",
    )


def _request() -> TestGenerationRequest:
    return TestGenerationRequest(
        should_generate=True,
        reason="生成极端样例",
        priority="high",
        focus_categories=["large"],
        max_cases=20,
        seed=42,
        max_generation_seconds=10,
    )


def test_reassess_prompt_compacts_ext_run_with_failed_samples(monkeypatch) -> None:
    monkeypatch.setenv("LMA_REASSESS_FAILED_TOP_K", "1")
    monkeypatch.setenv("LMA_REASSESS_VALUE_PREVIEW_CHARS", "100")

    huge_row = [1] * 20000
    base_run = RunResult(
        results=[
            TestCaseResult(
                index=0,
                passed=True,
                input={"matrix": [[1, 0], [1, 1]]},
                expected=2,
                actual=2,
            )
        ],
        elapsed_ms=5.5,
    )
    ext_run = RunResult(
        results=[
            TestCaseResult(
                index=0,
                passed=False,
                input={"matrix": [huge_row, huge_row]},
                expected=20000,
                actual=19999,
                error="ValueError: mismatch at boundary",
            ),
            TestCaseResult(
                index=1,
                passed=False,
                input={"matrix": [[1, 1], [1, 1]]},
                expected=4,
                actual=3,
                error="",
            ),
        ],
        elapsed_ms=321.4,
    )

    prompt = build_reviewer_reassess_prompt(
        problem=_problem(),
        draft=_draft(),
        review_before=_review(),
        base_run=base_run,
        ext_run=ext_run,
        request=_request(),
    )
    payload = json.loads(prompt)
    ext_payload = payload["ext_run"]

    assert "results" not in ext_payload
    assert ext_payload["total"] == 2
    assert ext_payload["failed_samples_total"] == 2
    assert ext_payload["failed_samples_included"] == 1
    assert len(ext_payload["failed_samples"]) == 1

    failed = ext_payload["failed_samples"][0]
    assert failed["error_type"] == "ValueError"
    assert "mismatch at boundary" in failed["message"]
    assert "bytes=" in failed["input_summary"]
    assert "preview=" in failed["input_summary"]
