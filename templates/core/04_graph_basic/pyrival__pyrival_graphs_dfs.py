"""
[模板元信息 v1]
模板ID: 04_graph_basic_pyrival_pyrival_graphs_dfs
模板名: pyrival__pyrival_graphs_dfs
所属类别: 04_graph_basic
来源: pyrival
来源相对路径: vendor/pyrival/graphs/dfs.py
语言: python
"""

def dfs(graph, start=0):
    n = len(graph)

    dp = [0] * n
    visited, finished = [False] * n, [False] * n

    stack = [start]
    while stack:
        start = stack[-1]

        # push unvisited children into stack
        if not visited[start]:
            visited[start] = True
            for child in graph[start]:
                if not visited[child]:
                    stack.append(child)

        else:
            stack.pop()

            # base case
            dp[start] += 1

            # update with finished children
            for child in graph[start]:
                if finished[child]:
                    dp[start] += dp[child]

            finished[start] = True

    return visited, dp
