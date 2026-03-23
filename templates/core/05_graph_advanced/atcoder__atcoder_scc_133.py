"""
[模板元信息 v1]
模板ID: 05_graph_advanced_atcoder_atcoder_scc_133
模板名: atcoder__atcoder_scc_133
所属类别: 05_graph_advanced
来源: atcoder
来源相对路径: vendor/atcoder/scc.py
语言: python
"""

import typing

import atcoder._scc


class SCCGraph:
    def __init__(self, n: int = 0) -> None:
        self._internal = atcoder._scc.SCCGraph(n)

    def add_edge(self, from_vertex: int, to_vertex: int) -> None:
        n = self._internal.num_vertices()
        assert 0 <= from_vertex < n
        assert 0 <= to_vertex < n
        self._internal.add_edge(from_vertex, to_vertex)

    def scc(self) -> typing.List[typing.List[int]]:
        return self._internal.scc()
