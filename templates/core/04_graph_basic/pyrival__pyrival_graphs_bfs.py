"""
[模板元信息 v1]
模板ID: 04_graph_basic_pyrival_pyrival_graphs_bfs
模板名: pyrival__pyrival_graphs_bfs
所属类别: 04_graph_basic
来源: pyrival
来源相对路径: vendor/pyrival/graphs/bfs.py
语言: python
"""

def bfs(graph, start=0):
    used = [False] * len(graph)
    used[start] = True
    q = [start]
    for v in q:
        for w in graph[v]:
            if not used[w]:
                used[w] = True
                q.append(w)


def layers(graph, start=0):
    used = [False] * len(graph)
    used[start] = True
    q, ret = [start], []
    while q:
        nq = []
        ret.append(q)
        for v in q:
            for w in graph[v]:
                if not used[w]:
                    used[w] = True
                    nq.append(w)
        q = nq
    return ret
