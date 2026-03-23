"""
[模板元信息 v1]
模板名: bit
所属类别: 01_engineering_and_utils
说明: 用于基础工程与通用工具相关题目的 `bit` 模板实现。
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
