"""
[模板元信息 v1]
模板ID: 04_graph_basic_pyrival_pyrival_graphs_prim
模板名: pyrival__pyrival_graphs_prim
所属类别: 04_graph_basic
来源: pyrival
来源相对路径: vendor/pyrival/graphs/prim.py
语言: python
"""

def prim(n, adj):
    total_weight = 0
    selected, min_e = [False] * n, [[float("inf"), -1] for _ in range(n)]
    mst_edges = []

    min_e[0][0] = 0

    for i in range(n):
        v = -1

        for j in range(n):
            if (not selected[j]) and ((v == -1) or (min_e[j][0] < min_e[v][0])):
                v = j

        if min_e[v][0] == float("inf"):
            return None, None

        selected[v] = True
        total_weight += min_e[v][0]

        if min_e[v][1] != -1:
            mst_edges.append((v, min_e[v][1]))

        for to in range(n):
            if adj[v][to] < min_e[to][0]:
                min_e[to] = [adj[v][to], v]

    return mst_edges, total_weight
