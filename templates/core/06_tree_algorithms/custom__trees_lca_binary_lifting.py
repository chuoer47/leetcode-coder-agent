"""
[模板元信息 v1]
模板ID: 06_tree_algorithms_custom_trees_lca_binary_lifting
模板名: custom__trees_lca_binary_lifting
所属类别: 06_tree_algorithms
来源: custom
来源相对路径: core/trees/lca_binary_lifting.py
语言: python
"""

from __future__ import annotations


def build_lca(n: int, edges: list[list[int]], root: int = 0):
    graph = [[] for _ in range(n)]
    for x, y, w in edges:
        graph[x].append((y, w))
        graph[y].append((x, w))

    log = max(1, n.bit_length())
    parent = [[-1] * log for _ in range(n)]
    depth = [0] * n
    dist = [0] * n

    def dfs(node: int, fa: int) -> None:
        parent[node][0] = fa
        for nxt, weight in graph[node]:
            if nxt == fa:
                continue
            depth[nxt] = depth[node] + 1
            dist[nxt] = dist[node] + weight
            dfs(nxt, node)

    dfs(root, -1)
    for j in range(log - 1):
        for node in range(n):
            fa = parent[node][j]
            if fa != -1:
                parent[node][j + 1] = parent[fa][j]
    return parent, depth, dist


def kth_ancestor(node: int, k: int, parent: list[list[int]]) -> int:
    bit = 0
    while k:
        if k & 1:
            node = parent[node][bit]
            if node == -1:
                return -1
        k >>= 1
        bit += 1
    return node


def lca(x: int, y: int, parent: list[list[int]], depth: list[int]) -> int:
    if depth[x] > depth[y]:
        x, y = y, x
    y = kth_ancestor(y, depth[y] - depth[x], parent)
    if x == y:
        return x
    for bit in range(len(parent[0]) - 1, -1, -1):
        if parent[x][bit] != parent[y][bit]:
            x = parent[x][bit]
            y = parent[y][bit]
    return parent[x][0]


def tree_distance(x: int, y: int, parent: list[list[int]], depth: list[int], dist: list[int]) -> int:
    anc = lca(x, y, parent, depth)
    return dist[x] + dist[y] - 2 * dist[anc]
