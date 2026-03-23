"""
[模板元信息 v1]
模板ID: 13_search_and_pruning_custom_binary_search_binary_search_on_answer
模板名: custom__binary_search_binary_search_on_answer
所属类别: 13_search_and_pruning
来源: custom
来源相对路径: core/binary_search/binary_search_on_answer.py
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
