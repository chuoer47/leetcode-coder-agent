"""
[模板元信息 v1]
模板名: graphs_find_path
所属类别: 01_engineering_and_utils
说明: 用于基础工程与通用工具相关题目的 `graphs_find_path` 模板实现。
语言: python
"""

def find_path(start, end, parents):
    """ Constructs a path between two vertices, given the parents of all vertices. """
    path, parent = [], end

    while parent != parents[start]:
        path.append(parent)
        parent = parents[parent]

    return path[::-1]
