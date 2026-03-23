"""
[模板元信息 v1]
模板ID: 01_engineering_and_utils_pyrival_pyrival_numerical_iroot
模板名: pyrival__pyrival_numerical_iroot
所属类别: 01_engineering_and_utils
来源: pyrival
来源相对路径: vendor/pyrival/numerical/iroot.py
语言: python
"""

def iroot(n, k=2):
    if n == 0:
        return 0
    if n < 0:
        return -iroot(-n, k) if k & 1 else None
    u, s = n, n + 1
    while u < s:
        s = u
        t = (k - 1) * s + n // s**(k - 1)
        u = t // k
    return s
