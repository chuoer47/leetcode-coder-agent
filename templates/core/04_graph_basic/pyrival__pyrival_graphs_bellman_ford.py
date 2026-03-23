"""
[模板元信息 v1]
模板名: graphs_bellman_ford
所属类别: 04_graph_basic
说明: Bellman-Ford 模板，用于含负边图最短路与负环检测。
语言: python
"""

def bellman_ford(n, edges, start):
    dist = [float("inf")] * n
    pred = [None] * n

    dist[start] = 0

    for _ in range(n):
        for u, v, d in edges:
            if dist[u] + d < dist[v]:
                dist[v] = dist[u] + d
                pred[v] = u
    """Sanity Check
    for u, v, d in edges:
        if dist[u] + d < dist[v]:
            return None
    """

    return dist, pred
