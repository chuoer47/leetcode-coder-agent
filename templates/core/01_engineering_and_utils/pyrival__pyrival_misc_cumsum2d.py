"""
[模板元信息 v1]
模板ID: 01_engineering_and_utils_pyrival_pyrival_misc_cumsum2d
模板名: pyrival__pyrival_misc_cumsum2d
所属类别: 01_engineering_and_utils
来源: pyrival
来源相对路径: vendor/pyrival/misc/cumsum2d.py
语言: python
"""

def cumsum2d(A):  # Input 2D square int matrix N x N
    n = len(A)
    p = [[0] * (n + 1) for _ in range(n + 1)]
    for i, Ai in enumerate(A):
        pi, pii = p[i], p[i + 1]
        for j, Aij in enumerate(Ai):
            pii[j + 1] = Ai[j] + pi[j + 1] + pii[j] - pi[j]

    return lambda a, b, x, y: p[x][y] - p[x][b] - p[a][y] + p[a][b]
