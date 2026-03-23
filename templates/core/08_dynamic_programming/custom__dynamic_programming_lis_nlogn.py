"""
[模板元信息 v1]
模板ID: 08_dynamic_programming_custom_dynamic_programming_lis_nlogn
模板名: custom__dynamic_programming_lis_nlogn
所属类别: 08_dynamic_programming
来源: custom
来源相对路径: core/dynamic_programming/lis_nlogn.py
语言: python
"""

from __future__ import annotations

from bisect import bisect_left


def lis_length(nums: list[int]) -> int:
    tails: list[int] = []
    for value in nums:
        pos = bisect_left(tails, value)
        if pos == len(tails):
            tails.append(value)
        else:
            tails[pos] = value
    return len(tails)
