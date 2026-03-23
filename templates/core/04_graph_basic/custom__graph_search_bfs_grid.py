"""
[模板元信息 v1]
模板名: graph_search_bfs_grid
所属类别: 04_graph_basic
说明: BFS 模板，用于最短步数或分层遍历类问题。
语言: python
"""

from __future__ import annotations

from collections import deque

DIR4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def shortest_path_in_grid(grid: list[list[int]], start: tuple[int, int], target: tuple[int, int]) -> int:
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    queue = deque([(start[0], start[1], 0)])
    visited = {start}

    while queue:
        row, col, dist = queue.popleft()
        if (row, col) == target:
            return dist

        for dr, dc in DIR4:
            nr = row + dr
            nc = col + dc
            if not (0 <= nr < rows and 0 <= nc < cols):
                continue
            if grid[nr][nc] == 1:
                continue
            if (nr, nc) in visited:
                continue
            visited.add((nr, nc))
            queue.append((nr, nc, dist + 1))

    return -1
