"""
模板名：快速幂
适用场景：幂取模、矩阵快速幂外层框架。
复杂度：O(log exp)。
"""

from __future__ import annotations


def fast_power(base: int, exp: int, mod: int) -> int:
    result = 1 % mod
    base %= mod
    while exp > 0:
        if exp & 1:
            result = result * base % mod
        base = base * base % mod
        exp >>= 1
    return result
