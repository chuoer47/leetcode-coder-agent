"""
模板名：单调栈
适用场景：
- 下一个更大/更小元素
- 每个位置向左/向右第一个满足条件的位置
时间复杂度：O(n)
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
