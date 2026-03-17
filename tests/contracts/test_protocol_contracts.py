from __future__ import annotations

import json

import pytest

from leetcode_multi_agent.model import Problem, ReviewResult, RunResult, SolutionDraft, TestCase, TestCaseResult, TestGenerationRequest
from leetcode_multi_agent.prompts import (
    build_note_user_prompt,
    build_reviewer_reassess_prompt,
    build_reviewer_test_request_prompt,
    build_reviewer_user_prompt,
    build_score_agent_user_prompt,
    build_solver_user_prompt,
    build_test_agent_user_prompt,
)
from leetcode_multi_agent.protocols import (
    PROTOCOL_SCHEMA_VERSION,
    ProtocolSemanticError,
    ProtocolValidationError,
    ProtocolVersionError,
    coerce_schema_version,
    parse_note_response,
    parse_review_response,
    parse_score_response,
    parse_solver_response,
    parse_test_agent_response,
    parse_test_request_response,
    with_schema_version,
)


def _problem() -> Problem:
    return Problem(
        slug="two-sum",
        title="两数之和",
        description="desc",
        function_name="two_sum",
        signature="def two_sum(nums: list[int], target: int) -> list[int]:",
        constraints=["2 <= n <= 1e5"],
        tests=[TestCase(input={"nums": [2, 7, 11, 15], "target": 9}, expected=[0, 1], unordered=True)],
    )


def _draft() -> SolutionDraft:
    return SolutionDraft(
        approach="hash",
        time_complexity="O(n)",
        space_complexity="O(n)",
        code="def two_sum(nums: list[int], target: int) -> list[int]:\n    return [0, 1]\n",
        solver_profile="baseline",
    )


def _run_result() -> RunResult:
    return RunResult(
        results=[
            TestCaseResult(
                index=0,
                passed=True,
                input={"nums": [2, 7, 11, 15], "target": 9},
                expected=[0, 1],
                actual=[0, 1],
            )
        ],
        elapsed_ms=12.3,
    )


def _review() -> ReviewResult:
    return ReviewResult(
        decision="accept",
        rationale="ok",
        issues=[],
        improved_code=None,
        risk_level="low",
        risk_score=10,
        risk_tags=["base_pass"],
        next_action="retest",
    )


def _request() -> TestGenerationRequest:
    return TestGenerationRequest(
        should_generate=True,
        reason="need ext tests",
        priority="medium",
        focus_categories=["edge", "random"],
        max_cases=20,
        seed=42,
        max_generation_seconds=5,
    )


def test_coerce_schema_version_loose_read_when_missing() -> None:
    assert coerce_schema_version({"x": 1}) == PROTOCOL_SCHEMA_VERSION


def test_coerce_schema_version_unsupported_raises() -> None:
    with pytest.raises(ProtocolVersionError):
        coerce_schema_version({"schema_version": "v2"})


def test_with_schema_version_strict_write() -> None:
    payload = with_schema_version({"schema_version": "v0", "a": 1})
    assert payload["schema_version"] == PROTOCOL_SCHEMA_VERSION
    assert payload["a"] == 1


def test_solver_protocol_contract() -> None:
    resp = {
        "schema_version": "v1",
        "approach": "hash",
        "time_complexity": "O(n)",
        "space_complexity": "O(n)",
        "code": "def two_sum(nums: list[int], target: int) -> list[int]:\n    return [0, 1]\n",
    }
    draft = parse_solver_response(resp, solver_profile="baseline")
    assert draft.solver_profile == "baseline"


def test_solver_protocol_invalid_contract() -> None:
    with pytest.raises(ProtocolValidationError):
        parse_solver_response({"schema_version": "v1", "code": ""}, solver_profile="baseline")


def test_reviewer_review_contract() -> None:
    resp = {
        "schema_version": "v1",
        "decision": "accept",
        "rationale": "ok",
        "issues": [],
        "improved_code": None,
        "risk_level": "low",
        "risk_score": 10,
        "risk_tags": ["x"],
        "next_action": "stop",
    }
    review = parse_review_response(resp, default_action="stop")
    assert review.next_action == "stop"


def test_reviewer_review_contract_fallback_risk_level() -> None:
    resp = {
        "schema_version": "v1",
        "decision": "accept",
        "rationale": "ok",
        "issues": [],
        "improved_code": None,
        "risk_level": "",
        "risk_score": 82,
        "risk_tags": ["x"],
        "next_action": "stop",
    }
    review = parse_review_response(resp, default_action="stop")
    assert review.risk_level == "high"


def test_reviewer_test_request_invalid_semantic() -> None:
    with pytest.raises(ProtocolSemanticError):
        parse_test_request_response(
            {
                "schema_version": "v1",
                "should_generate": True,
                "reason": "ok",
                "priority": "urgent",
                "focus_categories": ["edge"],
                "max_cases": 10,
                "seed": 1,
                "max_generation_seconds": 3,
            },
            default_request=_request(),
        )


def test_score_contract_invalid_missing_field() -> None:
    with pytest.raises(ProtocolValidationError):
        parse_score_response(
            {
                "schema_version": "v1",
                "confidence": 0.8,
                "rationale": {},
                "scores": {"correctness": 90},
            }
        )


def test_test_agent_contract() -> None:
    parsed = parse_test_agent_response(
        {
            "schema_version": "v1",
            "test_plan": {"k": 1},
            "generator_script": "print('[]')",
        }
    )
    assert parsed.schema_version == "v1"


def test_note_contract() -> None:
    parsed = parse_note_response(
        {
            "schema_version": "v1",
            "template_card": "card",
            "reflection": "reflect",
            "mistake_patterns": ["m"],
            "trigger_signals": ["t"],
        }
    )
    assert parsed.template_card == "card"


def test_prompt_builders_always_include_schema_version() -> None:
    p = _problem()
    d = _draft()
    r = _review()
    rr = _run_result()
    req = _request()

    prompts = [
        build_solver_user_prompt(p, solver_profile="baseline"),
        build_reviewer_user_prompt(p, d, rr),
        build_reviewer_test_request_prompt(p, d, r, rr, round_index=0, default_request=req),
        build_reviewer_reassess_prompt(p, d, r, rr, rr, req),
        build_test_agent_user_prompt(p, d, req, r),
        build_score_agent_user_prompt({"x": 1}),
        build_note_user_prompt(p, d.code, r, rr),
    ]
    for item in prompts:
        payload = json.loads(item)
        assert payload["schema_version"] == "v1"
