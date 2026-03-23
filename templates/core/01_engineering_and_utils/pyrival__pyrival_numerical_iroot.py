"""
[模板元信息 v1]
模板名: numerical_iroot
所属类别: 01_engineering_and_utils
说明: 用于基础工程与通用工具相关题目的 `numerical_iroot` 模板实现。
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
