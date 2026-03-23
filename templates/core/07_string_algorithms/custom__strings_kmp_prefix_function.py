"""
[模板元信息 v1]
模板名: strings_kmp_prefix_function
所属类别: 07_string_algorithms
说明: KMP 模板，用于字符串模式匹配。
语言: python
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
