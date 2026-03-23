"""
[模板元信息 v1]
模板名: data_structures_fenwick_prefix_max
所属类别: 02_basic_data_structures
说明: 树状数组模板，用于前缀统计与高效单点更新。
语言: python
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
