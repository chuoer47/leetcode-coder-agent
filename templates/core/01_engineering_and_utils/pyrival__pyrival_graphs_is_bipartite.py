"""
[模板元信息 v1]
模板ID: 01_engineering_and_utils_pyrival_pyrival_graphs_is_bipartite
模板名: pyrival__pyrival_graphs_is_bipartite
所属类别: 01_engineering_and_utils
来源: pyrival
来源相对路径: vendor/pyrival/graphs/is_bipartite.py
语言: python
"""

def is_bipartite(graph):
    n = len(graph)
    color = [-1] * n

    for start in range(n):
        if color[start] == -1:
            color[start] = 0
            stack = [start]

            while stack:
                parent = stack.pop()

                for child in graph[parent]:
                    if color[child] == -1:
                        color[child] = 1 - color[parent]
                        stack.append(child)
                    elif color[parent] == color[child]:
                        return False, color

    return True, color
