"""
[模板元信息 v1]
模板ID: 07_string_algorithms_pyrival_pyrival_strings_lcs
模板名: pyrival__pyrival_strings_lcs
所属类别: 07_string_algorithms
来源: pyrival
来源相对路径: vendor/pyrival/strings/lcs.py
语言: python
"""

def lcs(a, b):
    lengths = [[0] * (len(b) + 1) for i in range(len(a) + 1)]

    for i, x in enumerate(a):
        for j, y in enumerate(b):
            if x == y:
                lengths[i + 1][j + 1] = lengths[i][j] + 1
            else:
                lengths[i + 1][j + 1] = max(lengths[i + 1][j], lengths[i][j + 1])

    result = []
    x, y = len(a), len(b)
    while x != 0 and y != 0:
        if lengths[x][y] == lengths[x - 1][y]:
            x -= 1
        elif lengths[x][y] == lengths[x][y - 1]:
            y -= 1
        else:
            result.append(a[x - 1])
            x -= 1
            y -= 1

    return result[::-1]


def lps(s):
    return lcs(s, s[::-1])
