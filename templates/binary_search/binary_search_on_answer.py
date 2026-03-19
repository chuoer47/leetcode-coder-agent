"""
模板名：答案二分
适用场景：
- 目标答案在数值空间内，且存在单调可行性判定
- 常见于“最小化最大值 / 最大化最小值”
时间复杂度：O(log R * check)
"""

from __future__ import annotations

from collections.abc import Callable


def binary_search_min_answer(left: int, right: int, feasible: Callable[[int], bool]) -> int:
    while left < right:
        middle = (left + right) // 2
        if feasible(middle):
            right = middle
        else:
            left = middle + 1
    return left
