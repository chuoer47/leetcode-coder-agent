"""
[模板元信息 v1]
模板ID: 02_basic_data_structures_atcoder_atcoder_fenwicktree
模板名: atcoder__atcoder_fenwicktree
所属类别: 02_basic_data_structures
来源: atcoder
来源相对路径: vendor/atcoder/fenwicktree.py
语言: python
"""

import typing


class FenwickTree:
    '''Reference: https://en.wikipedia.org/wiki/Fenwick_tree'''

    def __init__(self, n: int = 0) -> None:
        self._n = n
        self.data = [0] * n

    def add(self, p: int, x: typing.Any) -> None:
        assert 0 <= p < self._n

        p += 1
        while p <= self._n:
            self.data[p - 1] += x
            p += p & -p

    def sum(self, left: int, right: int) -> typing.Any:
        assert 0 <= left <= right <= self._n

        return self._sum(right) - self._sum(left)

    def _sum(self, r: int) -> typing.Any:
        s = 0
        while r > 0:
            s += self.data[r - 1]
            r -= r & -r

        return s
