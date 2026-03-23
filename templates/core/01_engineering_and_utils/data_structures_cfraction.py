"""
[模板元信息 v1]
模板名: data_structures_cfraction
所属类别: 01_engineering_and_utils
说明: 用于基础工程与通用工具相关题目的 `data_structures_cfraction` 模板实现。
语言: python
"""

def CFraction(frac):
    num, den = frac
    yield num // den
    num %= den
    while den != 1:
        num, den = den, num
        yield num // den
        num %= den


def CFrac2Frac(cfrac):
    num, den = 1, 0
    for u in reversed(cfrac):
        num, den = den + num * u, num
    return (num, den)
