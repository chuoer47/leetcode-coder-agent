"""
[模板元信息 v1]
模板名: graph_search_topological_sort
所属类别: 04_graph_basic
说明: 拓扑排序模板，用于 DAG 依赖关系求解。
语言: python
"""

from __future__ import annotations

from collections import deque


def topological_sort(graph: list[list[int]]) -> list[int]:
    n = len(graph)
    indegree = [0] * n
    for node in range(n):
        for nxt in graph[node]:
            indegree[nxt] += 1

    queue = deque(i for i, deg in enumerate(indegree) if deg == 0)
    order: list[int] = []
    while queue:
        node = queue.popleft()
        order.append(node)
        for nxt in graph[node]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)
    return order if len(order) == n else []
