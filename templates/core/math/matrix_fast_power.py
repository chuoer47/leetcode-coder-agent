"""
模板名：矩阵快速幂
适用场景：线性递推、状态转移矩阵。
复杂度：O(log exp * n^3)。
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
