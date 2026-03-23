"""
[模板元信息 v1]
模板名: graph_search_dijkstra_heap
所属类别: 02_basic_data_structures
说明: 堆结构模板，用于动态维护最值与优先级调度。
语言: python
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
