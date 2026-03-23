"""
[模板元信息 v1]
模板ID: 11_computational_geometry_pyrival_pyrival_geometry_convex_hull
模板名: pyrival__pyrival_geometry_convex_hull
所属类别: 11_computational_geometry
来源: pyrival
来源相对路径: vendor/pyrival/geometry/convex_hull.py
语言: python
"""

def remove_middle(a, b, c):
    cross = (a[0] - b[0]) * (c[1] - b[1]) - (a[1] - b[1]) * (c[0] - b[0])
    dot = (a[0] - b[0]) * (c[0] - b[0]) + (a[1] - b[1]) * (c[1] - b[1])
    return cross < 0 or cross == 0 and dot <= 0


def convex_hull(points):
    spoints = sorted(points)
    hull = []
    for p in spoints + spoints[::-1]:
        while len(hull) >= 2 and remove_middle(hull[-2], hull[-1], p):
            hull.pop()
        hull.append(p)
    hull.pop()
    return hull
