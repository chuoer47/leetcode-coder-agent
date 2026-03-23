"""
[模板元信息 v1]
模板ID: 02_basic_data_structures_custom_data_structures_segment_tree_range_add_sum
模板名: custom__data_structures_segment_tree_range_add_sum
所属类别: 02_basic_data_structures
来源: custom
来源相对路径: core/data_structures/segment_tree_range_add_sum.py
语言: python
"""

from __future__ import annotations


class SegmentTreeRangeAdd:
    def __init__(self, nums: list[int]) -> None:
        self.n = len(nums)
        self.tree = [0] * (self.n * 4 + 5)
        self.lazy = [0] * (self.n * 4 + 5)
        if self.n:
            self._build(1, 0, self.n - 1, nums)

    def _build(self, node: int, left: int, right: int, nums: list[int]) -> None:
        if left == right:
            self.tree[node] = nums[left]
            return
        mid = (left + right) // 2
        self._build(node * 2, left, mid, nums)
        self._build(node * 2 + 1, mid + 1, right, nums)
        self.tree[node] = self.tree[node * 2] + self.tree[node * 2 + 1]

    def _push(self, node: int, left: int, right: int) -> None:
        tag = self.lazy[node]
        if tag == 0 or left == right:
            return
        mid = (left + right) // 2
        lc = node * 2
        rc = node * 2 + 1
        self.tree[lc] += tag * (mid - left + 1)
        self.tree[rc] += tag * (right - mid)
        self.lazy[lc] += tag
        self.lazy[rc] += tag
        self.lazy[node] = 0

    def add(self, ql: int, qr: int, delta: int) -> None:
        self._add(1, 0, self.n - 1, ql, qr, delta)

    def _add(self, node: int, left: int, right: int, ql: int, qr: int, delta: int) -> None:
        if ql <= left and right <= qr:
            self.tree[node] += delta * (right - left + 1)
            self.lazy[node] += delta
            return
        self._push(node, left, right)
        mid = (left + right) // 2
        if ql <= mid:
            self._add(node * 2, left, mid, ql, qr, delta)
        if qr > mid:
            self._add(node * 2 + 1, mid + 1, right, ql, qr, delta)
        self.tree[node] = self.tree[node * 2] + self.tree[node * 2 + 1]

    def query(self, ql: int, qr: int) -> int:
        return self._query(1, 0, self.n - 1, ql, qr)

    def _query(self, node: int, left: int, right: int, ql: int, qr: int) -> int:
        if ql <= left and right <= qr:
            return self.tree[node]
        self._push(node, left, right)
        mid = (left + right) // 2
        answer = 0
        if ql <= mid:
            answer += self._query(node * 2, left, mid, ql, qr)
        if qr > mid:
            answer += self._query(node * 2 + 1, mid + 1, right, ql, qr)
        return answer
