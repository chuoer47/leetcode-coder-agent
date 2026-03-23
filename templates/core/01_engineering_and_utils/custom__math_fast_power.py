"""
[模板元信息 v1]
模板ID: 01_engineering_and_utils_custom_math_fast_power
模板名: custom__math_fast_power
所属类别: 01_engineering_and_utils
来源: custom
来源相对路径: core/math/fast_power.py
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
