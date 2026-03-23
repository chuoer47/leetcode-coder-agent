"""
[模板元信息 v1]
模板ID: 13_search_and_pruning_custom_binary_search_binary_search_boundary
模板名: custom__binary_search_binary_search_boundary
所属类别: 13_search_and_pruning
来源: custom
来源相对路径: core/binary_search/binary_search_boundary.py
语言: python
"""

from __future__ import annotations

from collections.abc import Callable


def first_true(left: int, right: int, check: Callable[[int], bool]) -> int:
    """在闭区间 [left, right] 内找第一个满足 check(mid)=True 的位置。"""
    answer = right + 1
    while left <= right:
        middle = (left + right) // 2
        if check(middle):
            answer = middle
            right = middle - 1
        else:
            left = middle + 1
    return answer


def last_true(left: int, right: int, check: Callable[[int], bool]) -> int:
    """在闭区间 [left, right] 内找最后一个满足 check(mid)=True 的位置。"""
    answer = left - 1
    while left <= right:
        middle = (left + right) // 2
        if check(middle):
            answer = middle
            left = middle + 1
        else:
            right = middle - 1
    return answer
