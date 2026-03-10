from __future__ import annotations

from ..models import Problem, ReviewResult, RunResult, SolutionDraft
from ..prompts import REVIEWER_SYSTEM_PROMPT, build_reviewer_user_prompt
from .base import BaseAgent


class ReviewerAgent(BaseAgent):
    def review(self, problem: Problem, draft: SolutionDraft, run_result: RunResult) -> ReviewResult:
        if self.is_stub:
            return self._review_stub(problem, run_result)

        response = self.backend.chat_json(
            system_prompt=REVIEWER_SYSTEM_PROMPT,
            user_prompt=build_reviewer_user_prompt(problem, draft, run_result),
            temperature=self.temperature,
        )

        decision = str(response.get("decision", "accept")).strip().lower()
        if decision not in {"accept", "revise"}:
            decision = "accept"

        improved_code = response.get("improved_code")
        if improved_code is not None:
            improved_code = str(improved_code)

        issues = response.get("issues", [])
        if not isinstance(issues, list):
            issues = [str(issues)]

        return ReviewResult(
            decision=decision,
            rationale=str(response.get("rationale", "")),
            issues=[str(item) for item in issues],
            improved_code=improved_code,
        )

    def _review_stub(self, problem: Problem, run_result: RunResult) -> ReviewResult:
        if run_result.all_passed:
            return ReviewResult(
                decision="accept",
                rationale="All local tests passed; keep current solution.",
                issues=[],
                improved_code=None,
            )

        issues = [
            "Some test cases failed.",
            "Edge-case handling may be incomplete.",
        ]

        if problem.slug == "two-sum":
            improved_code = """def two_sum(nums: list[int], target: int) -> list[int]:
    mapping = {}
    for idx, value in enumerate(nums):
        complement = target - value
        if complement in mapping:
            return [mapping[complement], idx]
        mapping[value] = idx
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
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = lo + (hi - lo) // 2
        if nums[mid] == target:
            return mid
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
"""
        else:
            improved_code = None

        return ReviewResult(
            decision="revise" if improved_code else "accept",
            rationale="Generated a safer revision due to failing tests." if improved_code else "No safe revision available.",
            issues=issues,
            improved_code=improved_code,
        )
