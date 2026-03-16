from __future__ import annotations

from ..models import Problem, ReviewResult, RunResult, SolutionDraft, TestGenerationRequest
from ..protocols import parse_review_response, parse_test_request_response
from ..prompts import (
    REVIEWER_REASSESS_PROMPT,
    REVIEWER_SYSTEM_PROMPT,
    REVIEWER_TEST_REQUEST_PROMPT,
    build_reviewer_reassess_prompt,
    build_reviewer_test_request_prompt,
    build_reviewer_user_prompt,
)
from .base import BaseAgent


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
        return parse_review_response(response, default_action="retest")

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
        return parse_test_request_response(response, default_request)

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
        return parse_review_response(response, default_action="stop")
