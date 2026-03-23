"""
[模板元信息 v1]
模板名: data_structures_monotonic_stack
所属类别: 03_advanced_data_structures
说明: 单调栈模板，用于最近更大/更小元素与区间贡献统计。
语言: python
"""

from __future__ import annotations


def next_greater_index(nums: list[int]) -> list[int]:
    n = len(nums)
    answer = [-1] * n
    stack: list[int] = []

    for index, value in enumerate(nums):
        while stack and nums[stack[-1]] < value:
            answer[stack.pop()] = index
        stack.append(index)

    return answer
