"""
模板名：边界二分
适用场景：
- 找最左满足条件的位置
- 找最右满足条件的位置
前提：判定函数关于下标单调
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
