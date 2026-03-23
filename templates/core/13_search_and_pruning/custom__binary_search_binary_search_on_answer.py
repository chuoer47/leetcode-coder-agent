"""
[模板元信息 v1]
模板名: binary_search_binary_search_on_answer
所属类别: 13_search_and_pruning
说明: 搜索模板，用于状态空间探索与解空间定位。
语言: python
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
