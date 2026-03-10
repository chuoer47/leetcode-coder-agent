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

        return ReviewResult(
            decision=decision,
            rationale=str(response.get("rationale", "")),
            issues=[str(item) for item in issues],
            improved_code=improved_code,
            risk_level=risk_level,
            risk_score=risk_score,
            risk_tags=[str(item) for item in risk_tags],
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
        )
