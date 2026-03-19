"""
模板名：拓扑排序（Kahn）
适用场景：DAG 上的依赖顺序、课程安排、状态转移。
复杂度：O(n + m)。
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
