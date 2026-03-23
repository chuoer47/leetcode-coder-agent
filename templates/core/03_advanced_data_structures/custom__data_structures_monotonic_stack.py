"""
[模板元信息 v1]
模板ID: 03_advanced_data_structures_custom_data_structures_monotonic_stack
模板名: custom__data_structures_monotonic_stack
所属类别: 03_advanced_data_structures
来源: custom
来源相对路径: core/data_structures/monotonic_stack.py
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
