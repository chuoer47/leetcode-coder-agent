"""
[模板元信息 v1]
模板ID: 10_polynomial_and_transforms_pyrival_pyrival_numerical_polynomial
模板名: pyrival__pyrival_numerical_polynomial
所属类别: 10_polynomial_and_transforms
来源: pyrival
来源相对路径: vendor/pyrival/numerical/polynomial.py
语言: python
"""

def poly(a, x):
    val = 0
    for ai in reversed(a):
        val *= x
        val += ai
    return val


def diff(a):
    return [a[i + 1] * (i + 1) for i in range(len(a) - 1)]


def divroot(a, x0):
    b, a[-1] = a[-1], 0
    for i in reversed(range(len(a) - 1)):
        a[i], b = a[i + 1] * x0 + b, a[i]
        a.pop()
    return a
