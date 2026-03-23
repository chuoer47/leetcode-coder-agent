"""
[模板元信息 v1]
模板ID: 01_engineering_and_utils_pyrival_pyrival_misc_as_integer_ratio
模板名: pyrival__pyrival_misc_as_integer_ratio
所属类别: 01_engineering_and_utils
来源: pyrival
来源相对路径: vendor/pyrival/misc/as_integer_ratio.py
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
