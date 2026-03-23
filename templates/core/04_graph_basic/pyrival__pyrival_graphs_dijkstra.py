"""
[模板元信息 v1]
模板ID: 04_graph_basic_pyrival_pyrival_graphs_dijkstra
模板名: pyrival__pyrival_graphs_dijkstra
所属类别: 04_graph_basic
来源: pyrival
来源相对路径: vendor/pyrival/graphs/dijkstra.py
语言: python
"""

from heapq import heappop, heappush


def dijkstra(n, graph, start):
    """ Uses Dijkstra's algortihm to find the shortest path between in a graph. """
    dist, parents = [float("inf")] * n, [-1] * n
    dist[start] = 0

    queue = [(0, start)]
    while queue:
        path_len, v = heappop(queue)
        if path_len == dist[v]:
            for w, edge_len in graph[v]:
                if edge_len + path_len < dist[w]:
                    dist[w], parents[w] = edge_len + path_len, v
                    heappush(queue, (edge_len + path_len, w))

    return dist, parents
