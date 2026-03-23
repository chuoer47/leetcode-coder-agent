"""
[模板元信息 v1]
模板名: misc_as_integer_ratio
所属类别: 01_engineering_and_utils
说明: 用于基础工程与通用工具相关题目的 `misc_as_integer_ratio` 模板实现。
语言: python
"""

import math


def as_integer_ratio(x, prec=53):
    if x == 0:
        return 0, 1
    a, b = math.frexp(x)
    a = int(a * (1 << prec))
    g = (a & -a).bit_length() - 1
    a >>= g
    b += g - prec
    return (a << b, 1) if b > 0 else (a, 1 << -b)
