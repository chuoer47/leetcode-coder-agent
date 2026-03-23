"""
模板名：懒删除堆
适用场景：堆中需要删除任意元素，但不想线性删除。
复杂度：均摊 O(log n)。
"""

from __future__ import annotations

from collections import Counter
import heapq


class LazyMinHeap:
    def __init__(self) -> None:
        self.heap: list[int] = []
        self.deleted: Counter[int] = Counter()
        self.size = 0

    def _clean(self) -> None:
        while self.heap and self.deleted[self.heap[0]] > 0:
            value = heapq.heappop(self.heap)
            self.deleted[value] -= 1

    def push(self, value: int) -> None:
        heapq.heappush(self.heap, value)
        self.size += 1

    def remove(self, value: int) -> None:
        self.deleted[value] += 1
        self.size -= 1

    def top(self) -> int:
        self._clean()
        return self.heap[0]

    def pop(self) -> int:
        self._clean()
        self.size -= 1
        return heapq.heappop(self.heap)
