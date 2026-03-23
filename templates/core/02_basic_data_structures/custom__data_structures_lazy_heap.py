"""
[模板元信息 v1]
模板ID: 02_basic_data_structures_custom_data_structures_lazy_heap
模板名: custom__data_structures_lazy_heap
所属类别: 02_basic_data_structures
来源: custom
来源相对路径: core/data_structures/lazy_heap.py
语言: python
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
