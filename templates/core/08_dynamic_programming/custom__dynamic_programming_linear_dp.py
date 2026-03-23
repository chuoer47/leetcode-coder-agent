"""
[模板元信息 v1]
模板ID: 08_dynamic_programming_custom_dynamic_programming_linear_dp
模板名: custom__dynamic_programming_linear_dp
所属类别: 08_dynamic_programming
来源: custom
来源相对路径: core/dynamic_programming/linear_dp.py
语言: python
"""

from __future__ import annotations


def house_robber(nums: list[int]) -> int:
    prev2 = 0
    prev1 = 0
    for value in nums:
        prev2, prev1 = prev1, max(prev1, prev2 + value)
    return prev1
