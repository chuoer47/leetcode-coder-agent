"""
[模板元信息 v1]
模板ID: 01_engineering_and_utils_pyrival_pyrival_graphs_find_path
模板名: pyrival__pyrival_graphs_find_path
所属类别: 01_engineering_and_utils
来源: pyrival
来源相对路径: vendor/pyrival/graphs/find_path.py
语言: python
"""

def find_path(start, end, parents):
    """ Constructs a path between two vertices, given the parents of all vertices. """
    path, parent = [], end

    while parent != parents[start]:
        path.append(parent)
        parent = parents[parent]

    return path[::-1]
