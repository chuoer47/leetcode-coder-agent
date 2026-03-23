"""
[模板元信息 v1]
模板ID: 04_graph_basic_pyrival_pyrival_graphs_bellman_ford
模板名: pyrival__pyrival_graphs_bellman_ford
所属类别: 04_graph_basic
来源: pyrival
来源相对路径: vendor/pyrival/graphs/bellman_ford.py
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
