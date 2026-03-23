"""
[模板元信息 v1]
模板ID: 04_graph_basic_custom_graph_search_bidirectional_bfs
模板名: custom__graph_search_bidirectional_bfs
所属类别: 04_graph_basic
来源: custom
来源相对路径: core/graph_search/bidirectional_bfs.py
语言: python
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Iterable
from typing import TypeVar

T = TypeVar("T")


def bidirectional_bfs(
    start: T,
    target: T,
    forward_neighbors: Callable[[T], Iterable[T]],
    backward_neighbors: Callable[[T], Iterable[T]],
) -> int:
    if start == target:
        return 0

    queue_start = deque([start])
    queue_end = deque([target])
    dist_start = {start: 0}
    dist_end = {target: 0}

    while queue_start and queue_end:
        if len(queue_start) <= len(queue_end):
            answer = _expand_one_side(queue_start, dist_start, dist_end, forward_neighbors)
        else:
            answer = _expand_one_side(queue_end, dist_end, dist_start, backward_neighbors)
        if answer != -1:
            return answer

    return -1


def _expand_one_side(queue, own_dist, other_dist, neighbors):
    for _ in range(len(queue)):
        current = queue.popleft()
        for nxt in neighbors(current):
            if nxt in own_dist:
                continue
            if nxt in other_dist:
                return own_dist[current] + 1 + other_dist[nxt]
            own_dist[nxt] = own_dist[current] + 1
            queue.append(nxt)
    return -1
