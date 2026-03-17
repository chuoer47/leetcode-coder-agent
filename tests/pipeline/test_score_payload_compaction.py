from __future__ import annotations

from pathlib import Path

from leetcode_multi_agent.config import Settings
from leetcode_multi_agent.llm import BaseLLMBackend
from leetcode_multi_agent.model import (
    GeneratedTestBundle,
    Problem,
    ReviewResult,
    RunResult,
    ScoreCard,
    SolutionDraft,
    TestCase,
    TestCaseResult,
    TestGenerationRequest,
    TestRoundResult,
)
from leetcode_multi_agent.orchestrator import MultiAgentOrchestrator


class _NoopBackend(BaseLLMBackend):
    backend_name = "openai"

    def __init__(self) -> None:
        super().__init__(model="fake-qwen")

    def chat_json(self, system_prompt: str, user_prompt: str, temperature: float = 0.2, metadata=None) -> dict:
        return {}


def test_score_payload_uses_compact_test_round_summary(tmp_path: Path) -> None:
    settings = Settings(
        backend="openai",
        model="fake-qwen",
        api_key="ollama",
        base_url="http://localhost:11434/v1",
        sandbox_backend="process",
        data_dir=tmp_path / "data",
        outputs_dir=tmp_path / "outputs",
        db_path=tmp_path / "data" / "practice.db",
    )
    orchestrator = MultiAgentOrchestrator(settings, backend=_NoopBackend())
    problem = Problem(
        slug="largest-submatrix-with-rearrangements",
        title="largest-submatrix-with-rearrangements",
        description="desc",
        function_name="largestSubmatrix",
        signature="def largestSubmatrix(matrix: list[list[int]]) -> int:",
        tests=[TestCase(input={"matrix": [[1, 0], [1, 1]]}, expected=2)],
    )
    draft = SolutionDraft(
        approach="sort heights",
        time_complexity="O(m*n*log n)",
        space_complexity="O(n)",
        code="def largestSubmatrix(matrix):\n    return 0\n",
        solver_profile="baseline",
    )
    review = ReviewResult(
        decision="accept",
        rationale="ok",
        issues=[],
        improved_code=None,
        risk_level="low",
        risk_score=15,
        risk_tags=["base_pass"],
        next_action="stop",
    )
    huge_row = [1] * 10000
    ext_run = RunResult(
        results=[
            TestCaseResult(
                index=0,
                passed=False,
                input={"matrix": [huge_row, huge_row]},
                expected=10000,
                actual=9999,
                error="ValueError: mismatch",
            )
        ],
        elapsed_ms=123.4,
    )
    test_round = TestRoundResult(
        round_index=1,
        request=TestGenerationRequest(
            should_generate=True,
            reason="ext",
            priority="high",
            focus_categories=["large"],
            max_cases=5,
            seed=42,
            max_generation_seconds=5,
        ),
        bundle=GeneratedTestBundle(
            schema_version="v1",
            test_plan={"strategy": "large"},
            generator_script="print('[]')",
            tests=[TestCase(input={"matrix": [huge_row]}, expected=1)],
            warnings=[],
        ),
        run_result=ext_run,
        review_after=review,
    )

    payload = orchestrator._build_score_payload(
        problem=problem,
        draft=draft,
        review=review,
        final_run=RunResult(results=[]),
        test_rounds=[test_round],
        rule_scorecard=ScoreCard(
            correctness=80,
            efficiency=80,
            robustness=80,
            readability=80,
            total=80,
        ),
    )
    row = payload.test_rounds[0]

    assert "results" not in row["run_result"]
    assert row["generated_tests_count"] == 1
    assert row["run_result"]["failed_samples_total"] == 1
    assert row["run_result"]["failed_samples_included"] == 1
