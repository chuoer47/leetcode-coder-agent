"""
[模板元信息 v1]
模板名: arrays_prefix_sum_1d
所属类别: 01_engineering_and_utils
说明: 用于基础工程与通用工具相关题目的 `arrays_prefix_sum_1d` 模板实现。
语言: python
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
