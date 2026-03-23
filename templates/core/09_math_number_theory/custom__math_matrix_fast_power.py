"""
[模板元信息 v1]
模板ID: 09_math_number_theory_custom_math_matrix_fast_power
模板名: custom__math_matrix_fast_power
所属类别: 09_math_number_theory
来源: custom
来源相对路径: core/math/matrix_fast_power.py
语言: python
"""

from __future__ import annotations


def matrix_mul(a: list[list[int]], b: list[list[int]], mod: int | None = None) -> list[list[int]]:
    rows = len(a)
    cols = len(b[0])
    inner = len(b)
    result = [[0] * cols for _ in range(rows)]
    for i in range(rows):
        for k in range(inner):
            if a[i][k] == 0:
                continue
            for j in range(cols):
                result[i][j] += a[i][k] * b[k][j]
                if mod is not None:
                    result[i][j] %= mod
    return result


def matrix_power(matrix: list[list[int]], exp: int, mod: int | None = None) -> list[list[int]]:
    size = len(matrix)
    result = [[1 if i == j else 0 for j in range(size)] for i in range(size)]
    base = [row[:] for row in matrix]
    while exp > 0:
        if exp & 1:
            result = matrix_mul(result, base, mod)
        base = matrix_mul(base, base, mod)
        exp >>= 1
    return result
