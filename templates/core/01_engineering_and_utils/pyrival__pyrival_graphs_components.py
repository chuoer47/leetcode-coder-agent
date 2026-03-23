"""
[模板元信息 v1]
模板ID: 01_engineering_and_utils_pyrival_pyrival_graphs_components
模板名: pyrival__pyrival_graphs_components
所属类别: 01_engineering_and_utils
来源: pyrival
来源相对路径: vendor/pyrival/graphs/components.py
语言: python
"""

def connected_components(n, graph):
    components, visited = [], [False] * n

    def dfs(start):
        component, stack = [], [start]

        while stack:
            start = stack[-1]

            if visited[start]:
                stack.pop()
                continue
            else:
                visited[start] = True
                component.append(start)

            for i in graph[start]:
                if not visited[i]:
                    stack.append(i)

        return component

    for i in range(n):
        if not visited[i]:
            components.append(dfs(i))

    return components
