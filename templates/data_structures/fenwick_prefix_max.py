"""
模板名：树状数组（前缀最大值）
适用场景：维护前缀最优值，例如 LIS 变形。
复杂度：单次更新/查询 O(log n)。
"""

from __future__ import annotations


class FenwickPrefixMax:
    def __init__(self, n: int) -> None:
        self.n = n
        self.bit = [float("-inf")] * (n + 1)

    def update(self, index: int, value: int) -> None:
        while index <= self.n:
            self.bit[index] = max(self.bit[index], value)
            index += index & -index

    def query(self, index: int) -> int:
        answer = float("-inf")
        while index > 0:
            answer = max(answer, self.bit[index])
            index -= index & -index
        return int(answer)
