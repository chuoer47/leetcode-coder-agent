from __future__ import annotations

from ..models import Problem, RetrievedMemory, SolutionDraft
from ..prompts import SOLVER_SYSTEM_PROMPT, build_solver_user_prompt
from .base import BaseAgent


class SolverAgent(BaseAgent):
    def solve(
        self,
        problem: Problem,
        solver_profile: str = "baseline",
        retrieved_memories: list[RetrievedMemory] | None = None,
    ) -> SolutionDraft:
        if self.is_stub:
            return self._solve_stub(problem, solver_profile)

        response = self.backend.chat_json(
            system_prompt=SOLVER_SYSTEM_PROMPT,
            user_prompt=build_solver_user_prompt(problem, solver_profile, retrieved_memories),
            temperature=self.temperature,
            metadata={
                "agent": "solver",
                "operation": "solve",
                "solver_profile": solver_profile,
                "problem_slug": problem.slug,
            },
        )
        return SolutionDraft(
            approach=str(response.get("approach", "")),
            time_complexity=str(response.get("time_complexity", "unknown")),
            space_complexity=str(response.get("space_complexity", "unknown")),
            code=str(response.get("code", "")),
            solver_profile=solver_profile,
        )

    def _solve_stub(self, problem: Problem, solver_profile: str) -> SolutionDraft:
        profile = solver_profile.strip().lower() or "baseline"

        if problem.slug == "two-sum":
            if profile == "conservative":
                code = """def two_sum(nums: list[int], target: int) -> list[int]:
    n = len(nums)
    for i in range(n):
        for j in range(i + 1, n):
            if nums[i] + nums[j] == target:
                return [i, j]
    return []
"""
                return SolutionDraft(
                    approach="保守策略：双重循环枚举所有下标组合。",
                    time_complexity="O(n^2)",
                    space_complexity="O(1)",
                    code=code,
                    solver_profile=profile,
                )

            code = """def two_sum(nums: list[int], target: int) -> list[int]:
    index_map = {}
    for idx, value in enumerate(nums):
        need = target - value
        if need in index_map:
            return [index_map[need], idx]
        index_map[value] = idx
    return []
"""
            return SolutionDraft(
                approach="哈希表记录已遍历元素，下标一次扫描命中。",
                time_complexity="O(n)",
                space_complexity="O(n)",
                code=code,
                solver_profile=profile,
            )

        if problem.slug == "valid-parentheses":
            if profile == "conservative":
                code = """def is_valid(s: str) -> bool:
    changed = True
    current = s
    while changed:
        changed = False
        nxt = current.replace('()', '').replace('[]', '').replace('{}', '')
        if nxt != current:
            changed = True
            current = nxt
    return current == ''
"""
                return SolutionDraft(
                    approach="保守策略：反复消去成对括号，直到字符串不再变化。",
                    time_complexity="O(n^2)",
                    space_complexity="O(n)",
                    code=code,
                    solver_profile=profile,
                )

            code = """def is_valid(s: str) -> bool:
    pair = {')': '(', ']': '[', '}': '{'}
    stack = []
    for ch in s:
        if ch in '([{':
            stack.append(ch)
        elif ch in pair:
            if not stack or stack[-1] != pair[ch]:
                return False
            stack.pop()
        else:
            return False
    return len(stack) == 0
"""
            return SolutionDraft(
                approach="栈保存左括号，遇到右括号即匹配栈顶。",
                time_complexity="O(n)",
                space_complexity="O(n)",
                code=code,
                solver_profile=profile,
            )

        if problem.slug == "binary-search":
            if profile == "conservative":
                code = """def search(nums: list[int], target: int) -> int:
    for idx, value in enumerate(nums):
        if value == target:
            return idx
    return -1
"""
                return SolutionDraft(
                    approach="保守策略：顺序扫描，优先正确性。",
                    time_complexity="O(n)",
                    space_complexity="O(1)",
                    code=code,
                    solver_profile=profile,
                )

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
                approach="标准二分查找，区间逐步折半。",
                time_complexity="O(log n)",
                space_complexity="O(1)",
                code=code,
                solver_profile=profile,
            )

        fallback = f"""def {problem.function_name}(*args, **kwargs):
    raise NotImplementedError('stub solver not implemented for this problem')
"""
        return SolutionDraft(
            approach="回退实现：当前题目尚未配置 stub 方案。",
            time_complexity="unknown",
            space_complexity="unknown",
            code=fallback,
            solver_profile=profile,
        )
