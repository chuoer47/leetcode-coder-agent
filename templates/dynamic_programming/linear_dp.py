"""
模板名：线性 DP
适用场景：
- 按顺序处理数组或字符串
- 当前状态只依赖前若干个状态
"""

from __future__ import annotations


def house_robber(nums: list[int]) -> int:
    prev2 = 0
    prev1 = 0
    for value in nums:
        prev2, prev1 = prev1, max(prev1, prev2 + value)
    return prev1
