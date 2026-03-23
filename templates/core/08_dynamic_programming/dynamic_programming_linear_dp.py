"""
[模板元信息 v1]
模板名: dynamic_programming_linear_dp
所属类别: 08_dynamic_programming
说明: 动态规划模板，用于多阶段状态转移求解。
语言: python
"""

from __future__ import annotations


def house_robber(nums: list[int]) -> int:
    prev2 = 0
    prev1 = 0
    for value in nums:
        prev2, prev1 = prev1, max(prev1, prev2 + value)
    return prev1
