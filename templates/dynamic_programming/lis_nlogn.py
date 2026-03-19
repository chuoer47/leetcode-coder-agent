"""
模板名：最长上升子序列（LIS）
适用场景：严格递增子序列长度。
复杂度：O(n log n)。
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
