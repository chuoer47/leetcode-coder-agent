"""
[模板元信息 v1]
模板ID: 02_basic_data_structures_custom_data_structures_fenwick_prefix_max
模板名: custom__data_structures_fenwick_prefix_max
所属类别: 02_basic_data_structures
来源: custom
来源相对路径: core/data_structures/fenwick_prefix_max.py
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
