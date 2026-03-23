"""
[模板元信息 v1]
模板名: math_fast_power
所属类别: 01_engineering_and_utils
说明: 快速幂模板，用于高效幂运算与矩阵快速幂。
语言: python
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
