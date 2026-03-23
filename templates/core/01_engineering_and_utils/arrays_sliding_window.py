"""
[模板元信息 v1]
模板名: arrays_sliding_window
所属类别: 01_engineering_and_utils
说明: 用于基础工程与通用工具相关题目的 `arrays_sliding_window` 模板实现。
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
