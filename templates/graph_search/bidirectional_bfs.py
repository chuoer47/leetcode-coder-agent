"""
模板名：双向 BFS
适用场景：
- 起点和终点都明确
- 状态图边权一致
- 单向 BFS 状态空间较大时
注意事项：
- 每轮扩展较小的一侧，通常更快
- 需要为正向和反向各自提供邻居生成函数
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
