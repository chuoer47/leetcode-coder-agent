"""
模板名：KMP / 前缀函数
适用场景：
- 模式串匹配
- 前后缀重合分析
时间复杂度：O(n + m)
"""

from __future__ import annotations


def prefix_function(pattern: str) -> list[int]:
    pi = [0] * len(pattern)
    for index in range(1, len(pattern)):
        matched = pi[index - 1]
        while matched > 0 and pattern[index] != pattern[matched]:
            matched = pi[matched - 1]
        if pattern[index] == pattern[matched]:
            matched += 1
        pi[index] = matched
    return pi


def kmp_search(text: str, pattern: str) -> list[int]:
    if not pattern:
        return []

    pi = prefix_function(pattern)
    matched = 0
    positions: list[int] = []

    for index, ch in enumerate(text):
        while matched > 0 and ch != pattern[matched]:
            matched = pi[matched - 1]
        if ch == pattern[matched]:
            matched += 1
        if matched == len(pattern):
            positions.append(index - len(pattern) + 1)
            matched = pi[matched - 1]

    return positions
