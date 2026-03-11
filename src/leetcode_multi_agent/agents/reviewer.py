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


class ReviewerAgent(BaseAgent):
    def _normalize_review(self, response: dict, default_action: str = "stop") -> ReviewResult:
        decision = str(response.get("decision", "accept")).strip().lower()
        if decision not in {"accept", "revise"}:
            decision = "accept"

        improved_code = response.get("improved_code")
        if improved_code is not None:
            improved_code = str(improved_code)

        issues = response.get("issues", [])
        if not isinstance(issues, list):
            issues = [str(issues)]

        risk_level = str(response.get("risk_level", "medium")).strip().lower()
        if risk_level not in {"low", "medium", "high"}:
            risk_level = "medium"

        risk_score_raw = response.get("risk_score", 50)
        try:
            risk_score = float(risk_score_raw)
        except Exception:
            risk_score = 50.0
        risk_score = max(0.0, min(100.0, risk_score))

        risk_tags = response.get("risk_tags", [])
        if not isinstance(risk_tags, list):
            risk_tags = [str(risk_tags)]

        next_action = str(response.get("next_action", default_action)).strip().lower()
        if next_action not in {"stop", "retest"}:
            next_action = default_action

        return ReviewResult(
            decision=decision,
            rationale=str(response.get("rationale", "")),
            issues=[str(item) for item in issues],
            improved_code=improved_code,
            risk_level=risk_level,
            risk_score=risk_score,
            risk_tags=[str(item) for item in risk_tags],
            next_action=next_action,
        )

    def review(self, problem: Problem, draft: SolutionDraft, run_result: RunResult) -> ReviewResult:
        if self.is_stub:
            return self._review_stub(problem, run_result)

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
        if self.is_stub:
            return self._build_test_request_stub(review, base_run, round_index, default_request)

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
        if self.is_stub:
            return self._reassess_stub(review_before, base_run, ext_run)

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

    def _normalize_test_request(
        self,
        response: dict,
        default_request: TestGenerationRequest,
    ) -> TestGenerationRequest:
        should_generate = bool(response.get("should_generate", default_request.should_generate))
        reason = str(response.get("reason", default_request.reason))
        priority = str(response.get("priority", default_request.priority)).strip().lower()
        if priority not in {"low", "medium", "high"}:
            priority = default_request.priority

        focus = response.get("focus_categories", default_request.focus_categories)
        if not isinstance(focus, list):
            focus = default_request.focus_categories
        focus = [str(item).strip().lower() for item in focus if str(item).strip()]
        if not focus:
            focus = default_request.focus_categories

        try:
            max_cases = int(response.get("max_cases", default_request.max_cases))
        except Exception:
            max_cases = default_request.max_cases
        max_cases = max(1, min(max_cases, max(default_request.max_cases, 5000)))

        try:
            seed = int(response.get("seed", default_request.seed))
        except Exception:
            seed = default_request.seed

        try:
            max_generation_seconds = float(
                response.get("max_generation_seconds", default_request.max_generation_seconds)
            )
        except Exception:
            max_generation_seconds = default_request.max_generation_seconds

        return TestGenerationRequest(
            should_generate=should_generate,
            reason=reason,
            priority=priority,
            focus_categories=focus,
            max_cases=max_cases,
            seed=seed,
            max_generation_seconds=max(1.0, max_generation_seconds),
        )

    def _build_test_request_stub(
        self,
        review: ReviewResult,
        base_run: RunResult,
        round_index: int,
        default_request: TestGenerationRequest,
    ) -> TestGenerationRequest:
        if round_index > 0:
            return TestGenerationRequest(
                should_generate=False,
                reason="已完成一轮扩展测试，默认停止。",
                priority="low",
                focus_categories=default_request.focus_categories,
                max_cases=default_request.max_cases,
                seed=default_request.seed,
                max_generation_seconds=default_request.max_generation_seconds,
            )

        should_generate = (not base_run.all_passed) or (review.risk_score >= 20) or review.next_action == "retest"
        reason = "基础样例风险较高，触发扩展测试" if should_generate else "基础样例稳定，暂不扩展"

        focus = list(default_request.focus_categories)
        text = " ".join(review.issues + review.risk_tags)
        if "边界" in text and "edge" not in focus:
            focus.append("edge")
        if "复杂度" in text and "adversarial" not in focus:
            focus.append("adversarial")
        if "性能" in text and "large" not in focus:
            focus.append("large")

        return TestGenerationRequest(
            should_generate=should_generate,
            reason=reason,
            priority="high" if should_generate else "low",
            focus_categories=focus,
            max_cases=default_request.max_cases,
            seed=default_request.seed,
            max_generation_seconds=default_request.max_generation_seconds,
        )

    def _reassess_stub(self, review_before: ReviewResult, base_run: RunResult, ext_run: RunResult) -> ReviewResult:
        if base_run.all_passed and ext_run.all_passed:
            return ReviewResult(
                decision="accept",
                rationale="基础样例和扩展样例均通过。",
                issues=[],
                improved_code=None,
                risk_level="low",
                risk_score=10.0,
                risk_tags=["扩展测试通过"],
                next_action="stop",
            )

        issues = []
        if not base_run.all_passed:
            issues.append("基础样例存在失败。")
        if not ext_run.all_passed:
            issues.append("扩展样例存在失败。")

        return ReviewResult(
            decision="revise",
            rationale="扩展测试发现风险，建议继续修正或复测。",
            issues=issues,
            improved_code=None,
            risk_level="high",
            risk_score=82.0,
            risk_tags=["扩展测试失败"],
            next_action="retest",
        )

    def _review_stub(self, problem: Problem, run_result: RunResult) -> ReviewResult:
        if run_result.all_passed:
            return ReviewResult(
                decision="accept",
                rationale="全部样例通过，当前实现可接受。",
                issues=[],
                improved_code=None,
                risk_level="low",
                risk_score=12.0,
                risk_tags=["样例通过", "复杂度可控"],
                next_action="retest",
            )

        issues = [
            "存在样例未通过，正确性不足。",
            "建议补充边界条件测试并重审逻辑。",
        ]

        if problem.slug == "two-sum":
            improved_code = """def two_sum(nums: list[int], target: int) -> list[int]:
    index_map = {}
    for idx, value in enumerate(nums):
        need = target - value
        if need in index_map:
            return [index_map[need], idx]
        index_map[value] = idx
    return []
"""
        elif problem.slug == "valid-parentheses":
            improved_code = """def is_valid(s: str) -> bool:
    mapping = {')': '(', ']': '[', '}': '{'}
    stack = []
    for ch in s:
        if ch in '([{':
            stack.append(ch)
        elif ch in mapping:
            if not stack or stack[-1] != mapping[ch]:
                return False
            stack.pop()
        else:
            return False
    return len(stack) == 0
"""
        elif problem.slug == "binary-search":
            improved_code = """def search(nums: list[int], target: int) -> int:
    left, right = 0, len(nums) - 1
    while left <= right:
        mid = left + (right - left) // 2
        if nums[mid] == target:
            return mid
        if nums[mid] < target:
            left = mid + 1
        else:
            right = mid - 1
    return -1
"""
        else:
            improved_code = None

        return ReviewResult(
            decision="revise" if improved_code else "accept",
            rationale="检测到失败用例，生成更稳妥版本用于二次验证。" if improved_code else "未能生成更优回退代码。",
            issues=issues,
            improved_code=improved_code,
            risk_level="high" if improved_code else "medium",
            risk_score=78.0 if improved_code else 55.0,
            risk_tags=["样例失败", "需修复"],
            next_action="retest",
        )
