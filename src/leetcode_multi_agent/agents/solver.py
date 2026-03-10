from __future__ import annotations

from ..models import Problem, SolutionDraft
from ..prompts import SOLVER_SYSTEM_PROMPT, build_solver_user_prompt
from .base import BaseAgent


class SolverAgent(BaseAgent):
    def solve(self, problem: Problem) -> SolutionDraft:
        if self.is_stub:
            return self._solve_stub(problem)

        response = self.backend.chat_json(
            system_prompt=SOLVER_SYSTEM_PROMPT,
            user_prompt=build_solver_user_prompt(problem),
            temperature=self.temperature,
        )
        return SolutionDraft(
            approach=str(response.get("approach", "")),
            time_complexity=str(response.get("time_complexity", "unknown")),
            space_complexity=str(response.get("space_complexity", "unknown")),
            code=str(response.get("code", "")),
        )

    def _solve_stub(self, problem: Problem) -> SolutionDraft:
        if problem.slug == "two-sum":
            code = """def two_sum(nums: list[int], target: int) -> list[int]:
    seen = {}
    for i, n in enumerate(nums):
        remain = target - n
        if remain in seen:
            return [seen[remain], i]
        seen[n] = i
    return []
"""
            return SolutionDraft(
                approach="Use hash map to store visited numbers and their indices.",
                time_complexity="O(n)",
                space_complexity="O(n)",
                code=code,
            )

        if problem.slug == "valid-parentheses":
            code = """def is_valid(s: str) -> bool:
    pairs = {')': '(', ']': '[', '}': '{'}
    stack = []
    for ch in s:
        if ch in pairs.values():
            stack.append(ch)
        elif ch in pairs:
            if not stack or stack[-1] != pairs[ch]:
                return False
            stack.pop()
        else:
            return False
    return not stack
"""
            return SolutionDraft(
                approach="Use stack to match each closing bracket with the latest opening bracket.",
                time_complexity="O(n)",
                space_complexity="O(n)",
                code=code,
            )

        if problem.slug == "binary-search":
            code = """def search(nums: list[int], target: int) -> int:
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
            return SolutionDraft(
                approach="Classic binary search on sorted array.",
                time_complexity="O(log n)",
                space_complexity="O(1)",
                code=code,
            )

        fallback = f"""def {problem.function_name}(*args, **kwargs):
    raise NotImplementedError('stub solver not implemented for this problem')
"""
        return SolutionDraft(
            approach="Fallback stub implementation.",
            time_complexity="unknown",
            space_complexity="unknown",
            code=fallback,
        )
