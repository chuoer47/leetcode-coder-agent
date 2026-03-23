"""
[模板元信息 v1]
模板ID: 02_basic_data_structures_custom_data_structures_segment_tree_point_update
模板名: custom__data_structures_segment_tree_point_update
所属类别: 02_basic_data_structures
来源: custom
来源相对路径: core/data_structures/segment_tree_point_update.py
语言: python
"""

from __future__ import annotations


class SegmentTree:
    def __init__(self, nums: list[int]) -> None:
        self.n = len(nums)
        self.size = 1
        while self.size < self.n:
            self.size <<= 1
        self.tree = [0] * (self.size * 2)
        for i, value in enumerate(nums):
            self.tree[self.size + i] = value
        for i in range(self.size - 1, 0, -1):
            self.tree[i] = self.tree[i * 2] + self.tree[i * 2 + 1]

    def update(self, index: int, value: int) -> None:
        pos = self.size + index
        self.tree[pos] = value
        pos //= 2
        while pos:
            self.tree[pos] = self.tree[pos * 2] + self.tree[pos * 2 + 1]
            pos //= 2

    def query(self, left: int, right: int) -> int:
        left += self.size
        right += self.size
        answer = 0
        while left < right:
            if left & 1:
                answer += self.tree[left]
                left += 1
            if right & 1:
                right -= 1
                answer += self.tree[right]
            left //= 2
            right //= 2
        return answer
