"""
[模板元信息 v1]
模板ID: 01_engineering_and_utils_atcoder_atcoder_bit
模板名: atcoder__atcoder_bit
所属类别: 01_engineering_and_utils
来源: atcoder
来源相对路径: vendor/atcoder/_bit.py
语言: python
"""

def _ceil_pow2(n: int) -> int:
    x = 0
    while (1 << x) < n:
        x += 1

    return x


def _bsf(n: int) -> int:
    x = 0
    while n % 2 == 0:
        x += 1
        n //= 2

    return x
