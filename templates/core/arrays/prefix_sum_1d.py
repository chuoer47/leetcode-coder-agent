"""
模板名：一维前缀和
适用场景：
- 多次查询闭区间 [l, r] 的元素和
- 将区间统计转为前缀差
时间复杂度：
- 构建 O(n)
- 单次查询 O(1)
注意事项：
- prefix[i] 表示前 i 个元素之和，区间 [l, r] = prefix[r + 1] - prefix[l]
"""

from __future__ import annotations


def build_prefix_sum(nums: list[int]) -> list[int]:
    prefix = [0] * (len(nums) + 1)
    for index, value in enumerate(nums):
        prefix[index + 1] = prefix[index] + value
    return prefix


def range_sum(prefix: list[int], left: int, right: int) -> int:
    if left > right:
        return 0
    return prefix[right + 1] - prefix[left]
