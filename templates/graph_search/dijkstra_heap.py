"""
模板名：Dijkstra（堆优化）
适用场景：非负边权单源最短路。
复杂度：O((n + m) log n)。
"""

from __future__ import annotations

import heapq


def dijkstra(graph: list[list[tuple[int, int]]], start: int) -> list[int]:
    n = len(graph)
    dist = [10**18] * n
    dist[start] = 0
    heap: list[tuple[int, int]] = [(0, start)]

    while heap:
        cur_dist, node = heapq.heappop(heap)
        if cur_dist != dist[node]:
            continue
        for nxt, weight in graph[node]:
            new_dist = cur_dist + weight
            if new_dist < dist[nxt]:
                dist[nxt] = new_dist
                heapq.heappush(heap, (new_dist, nxt))
    return dist
