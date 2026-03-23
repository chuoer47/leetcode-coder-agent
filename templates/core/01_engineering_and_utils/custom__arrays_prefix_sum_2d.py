"""
[模板元信息 v1]
模板名: arrays_prefix_sum_2d
所属类别: 01_engineering_and_utils
说明: 用于基础工程与通用工具相关题目的 `arrays_prefix_sum_2d` 模板实现。
语言: python
"""

from __future__ import annotations


def build_prefix_sum_2d(matrix: list[list[int]]) -> list[list[int]]:
    rows = len(matrix)
    cols = len(matrix[0]) if rows else 0
    prefix = [[0] * (cols + 1) for _ in range(rows + 1)]
    for r in range(rows):
        for c in range(cols):
            prefix[r + 1][c + 1] = (
                prefix[r][c + 1]
                + prefix[r + 1][c]
                - prefix[r][c]
                + matrix[r][c]
            )
    return prefix


def range_sum_2d(prefix: list[list[int]], r1: int, c1: int, r2: int, c2: int) -> int:
    return (
        prefix[r2 + 1][c2 + 1]
        - prefix[r1][c2 + 1]
        - prefix[r2 + 1][c1]
        + prefix[r1][c1]
    )
