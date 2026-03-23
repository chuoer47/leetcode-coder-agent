"""
[模板元信息 v1]
模板名: graphs_is_bipartite
所属类别: 01_engineering_and_utils
说明: 用于基础工程与通用工具相关题目的 `graphs_is_bipartite` 模板实现。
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
