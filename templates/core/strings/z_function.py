"""
模板名：Z 函数
适用场景：
- 计算每个位置与整体前缀的最长匹配长度
- 字符串匹配、周期性分析
时间复杂度：O(n)
"""

from __future__ import annotations


def z_function(text: str) -> list[int]:
    n = len(text)
    z = [0] * n
    left = 0
    right = 0
    for index in range(1, n):
        if index <= right:
            z[index] = min(right - index + 1, z[index - left])
        while index + z[index] < n and text[z[index]] == text[index + z[index]]:
            z[index] += 1
        if index + z[index] - 1 > right:
            left = index
            right = index + z[index] - 1
    return z
