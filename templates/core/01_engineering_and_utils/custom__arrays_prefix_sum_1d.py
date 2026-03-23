"""
[模板元信息 v1]
模板ID: 01_engineering_and_utils_custom_arrays_prefix_sum_1d
模板名: custom__arrays_prefix_sum_1d
所属类别: 01_engineering_and_utils
来源: custom
来源相对路径: core/arrays/prefix_sum_1d.py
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
