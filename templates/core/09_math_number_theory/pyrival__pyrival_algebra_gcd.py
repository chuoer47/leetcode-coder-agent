"""
[模板元信息 v1]
模板ID: 09_math_number_theory_pyrival_pyrival_algebra_gcd
模板名: pyrival__pyrival_algebra_gcd
所属类别: 09_math_number_theory
来源: pyrival
来源相对路径: vendor/pyrival/algebra/gcd.py
语言: python
"""

from functools import reduce


def gcd(x, y):
    """greatest common divisor of x and y"""
    while y:
        x, y = y, x % y
    return x


def extended_gcd(a, b):
    """returns gcd(a, b), s, r s.t. a * s + b * r == gcd(a, b)"""
    s, old_s = 0, 1
    r, old_r = b, a
    while r:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_s, s = s, old_s - q * s
    return old_r, old_s, (old_r - old_s * a) // b if b else 0


gcdm = lambda *args: reduce(gcd, args, 0)

lcm = lambda a, b: a * b // gcd(a, b)

lcmm = lambda *args: reduce(lcm, args, 1)
