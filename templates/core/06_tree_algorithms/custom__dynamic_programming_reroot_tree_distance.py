"""
[模板元信息 v1]
模板ID: 06_tree_algorithms_custom_dynamic_programming_reroot_tree_distance
模板名: custom__dynamic_programming_reroot_tree_distance
所属类别: 06_tree_algorithms
来源: custom
来源相对路径: core/dynamic_programming/reroot_tree_distance.py
语言: python
"""

from __future__ import annotations


def sum_of_distances_in_tree(n: int, edges: list[list[int]]) -> list[int]:
    graph = [[] for _ in range(n)]
    for x, y in edges:
        graph[x].append(y)
        graph[y].append(x)

    answer = [0] * n
    size = [1] * n

    def dfs(node: int, parent: int, depth: int) -> None:
        answer[0] += depth
        for nxt in graph[node]:
            if nxt == parent:
                continue
            dfs(nxt, node, depth + 1)
            size[node] += size[nxt]

    def reroot(node: int, parent: int) -> None:
        for nxt in graph[node]:
            if nxt == parent:
                continue
            answer[nxt] = answer[node] + n - 2 * size[nxt]
            reroot(nxt, node)

    dfs(0, -1, 0)
    reroot(0, -1)
    return answer
