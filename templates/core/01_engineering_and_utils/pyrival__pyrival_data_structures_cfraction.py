"""
[模板元信息 v1]
模板ID: 01_engineering_and_utils_pyrival_pyrival_data_structures_cfraction
模板名: pyrival__pyrival_data_structures_cfraction
所属类别: 01_engineering_and_utils
来源: pyrival
来源相对路径: vendor/pyrival/data_structures/CFraction.py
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
