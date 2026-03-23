"""
[模板元信息 v1]
模板名: data_structures_fenwick_sum
所属类别: 02_basic_data_structures
说明: 树状数组模板，用于前缀统计与高效单点更新。
语言: python
"""

from __future__ import annotations


class FenwickTree:
    def __init__(self, n: int) -> None:
        self.n = n
        self.bit = [0] * (n + 1)

    def add(self, index: int, delta: int) -> None:
        while index <= self.n:
            self.bit[index] += delta
            index += index & -index

    def prefix_sum(self, index: int) -> int:
        total = 0
        while index > 0:
            total += self.bit[index]
            index -= index & -index
        return total

    def range_sum(self, left: int, right: int) -> int:
        if left > right:
            return 0
        return self.prefix_sum(right) - self.prefix_sum(left - 1)
