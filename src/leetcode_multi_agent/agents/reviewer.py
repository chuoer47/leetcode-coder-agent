from __future__ import annotations

from ..models import Problem, ReviewResult, RunResult, SolutionDraft, TestGenerationRequest
from ..prompts import (
    REVIEWER_REASSESS_PROMPT,
    REVIEWER_SYSTEM_PROMPT,
    REVIEWER_TEST_REQUEST_PROMPT,
    build_reviewer_reassess_prompt,
    build_reviewer_test_request_prompt,
    build_reviewer_user_prompt,
)
from .base import BaseAgent


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


class ReviewerAgent(BaseAgent):
    def review(self, problem: Problem, draft: SolutionDraft, run_result: RunResult) -> ReviewResult:
        response = self.backend.chat_json(
            system_prompt=REVIEWER_SYSTEM_PROMPT,
            user_prompt=build_reviewer_user_prompt(problem, draft, run_result),
            temperature=self.temperature,
            metadata={
                "agent": "reviewer",
                "operation": "review",
                "problem_slug": problem.slug,
            },
        )
        return self._normalize_review(response, default_action="retest")

    def build_test_request(
        self,
        problem: Problem,
        draft: SolutionDraft,
        review: ReviewResult,
        base_run: RunResult,
        round_index: int,
        default_request: TestGenerationRequest,
    ) -> TestGenerationRequest:
        response = self.backend.chat_json(
            system_prompt=REVIEWER_TEST_REQUEST_PROMPT,
            user_prompt=build_reviewer_test_request_prompt(
                problem=problem,
                draft=draft,
                review=review,
                base_run=base_run,
                round_index=round_index,
                default_request=default_request,
            ),
            temperature=self.temperature,
            metadata={
                "agent": "reviewer",
                "operation": "build_test_request",
                "problem_slug": problem.slug,
                "round_index": round_index,
            },
        )
        return self._normalize_test_request(response, default_request)

    def reassess_with_extended_tests(
        self,
        problem: Problem,
        draft: SolutionDraft,
        review_before: ReviewResult,
        base_run: RunResult,
        ext_run: RunResult,
        request: TestGenerationRequest,
    ) -> ReviewResult:
        response = self.backend.chat_json(
            system_prompt=REVIEWER_REASSESS_PROMPT,
            user_prompt=build_reviewer_reassess_prompt(
                problem=problem,
                draft=draft,
                review_before=review_before,
                base_run=base_run,
                ext_run=ext_run,
                request=request,
            ),
            temperature=self.temperature,
            metadata={
                "agent": "reviewer",
                "operation": "reassess",
                "problem_slug": problem.slug,
            },
        )
        return self._normalize_review(response, default_action="stop")

    def _normalize_review(self, response: dict, default_action: str) -> ReviewResult:
        decision = str(response.get("decision", "")).strip().lower()
        if decision not in {"accept", "revise"}:
            raise ValueError(f"Reviewer 决策字段非法: {decision!r}")

        rationale = str(response.get("rationale", "")).strip()
        if not rationale:
            raise ValueError("Reviewer 返回空 rationale")

        issues_raw = response.get("issues", [])
        if not isinstance(issues_raw, list):
            raise ValueError("Reviewer issues 字段必须是数组")
        issues = [str(item) for item in issues_raw]

        improved_code = response.get("improved_code")
        if improved_code is not None:
            improved_code = str(improved_code)

        risk_level = str(response.get("risk_level", "")).strip().lower()
        if risk_level not in {"low", "medium", "high"}:
            raise ValueError(f"Reviewer risk_level 字段非法: {risk_level!r}")

        risk_score = float(response.get("risk_score", 50.0))
        risk_score = _clamp(risk_score, 0.0, 100.0)

        risk_tags_raw = response.get("risk_tags", [])
        if not isinstance(risk_tags_raw, list):
            raise ValueError("Reviewer risk_tags 字段必须是数组")
        risk_tags = [str(item) for item in risk_tags_raw]

        next_action = str(response.get("next_action", default_action)).strip().lower()
        if next_action not in {"stop", "retest"}:
            raise ValueError(f"Reviewer next_action 字段非法: {next_action!r}")

        return ReviewResult(
            decision=decision,
            rationale=rationale,
            issues=issues,
            improved_code=improved_code,
            risk_level=risk_level,
            risk_score=risk_score,
            risk_tags=risk_tags,
            next_action=next_action,
        )

    def _normalize_test_request(
        self,
        response: dict,
        default_request: TestGenerationRequest,
    ) -> TestGenerationRequest:
        should_generate = bool(response.get("should_generate", default_request.should_generate))
        reason = str(response.get("reason", "")).strip()
        if not reason:
            raise ValueError("Reviewer test request 返回空 reason")

        priority = str(response.get("priority", default_request.priority)).strip().lower()
        if priority not in {"low", "medium", "high"}:
            raise ValueError(f"Reviewer priority 字段非法: {priority!r}")

        focus_raw = response.get("focus_categories", default_request.focus_categories)
        if not isinstance(focus_raw, list):
            raise ValueError("Reviewer focus_categories 字段必须是数组")
        focus = [str(item).strip().lower() for item in focus_raw if str(item).strip()]
        if not focus:
            raise ValueError("Reviewer focus_categories 不能为空")

        max_cases = int(response.get("max_cases", default_request.max_cases))
        seed = int(response.get("seed", default_request.seed))
        max_generation_seconds = float(response.get("max_generation_seconds", default_request.max_generation_seconds))

        return TestGenerationRequest(
            should_generate=should_generate,
            reason=reason,
            priority=priority,
            focus_categories=focus,
            max_cases=max(1, max_cases),
            seed=seed,
            max_generation_seconds=max(1.0, max_generation_seconds),
        )
