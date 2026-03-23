"""
模板名：滑动窗口骨架
适用场景：
- 维护满足条件的最短/最长连续子数组
- 条件能随左右指针移动做增量更新
时间复杂度：O(n)
注意事项：
- 先扩右端，再在条件满足时收缩左端
- `is_valid()` 的定义决定窗口含义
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
