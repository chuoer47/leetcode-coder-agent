"""
模板名：线段树（单点修改、区间查询）
适用场景：需要支持单点改值和区间聚合。
复杂度：构建 O(n)，单次更新/查询 O(log n)。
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
