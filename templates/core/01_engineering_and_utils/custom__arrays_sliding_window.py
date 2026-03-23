"""
[模板元信息 v1]
模板ID: 01_engineering_and_utils_custom_arrays_sliding_window
模板名: custom__arrays_sliding_window
所属类别: 01_engineering_and_utils
来源: custom
来源相对路径: core/arrays/sliding_window.py
语言: python
"""

from __future__ import annotations

from collections import defaultdict


def longest_window_with_at_most_k_distinct(nums: list[int], k: int) -> int:
    counter: dict[int, int] = defaultdict(int)
    left = 0
    answer = 0

    for right, value in enumerate(nums):
        counter[value] += 1
        while len(counter) > k:
            drop = nums[left]
            counter[drop] -= 1
            if counter[drop] == 0:
                del counter[drop]
            left += 1
        answer = max(answer, right - left + 1)

    return answer
