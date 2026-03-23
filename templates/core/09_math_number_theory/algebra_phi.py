"""
[模板元信息 v1]
模板名: algebra_phi
所属类别: 09_math_number_theory
说明: 用于数学与数论相关题目的 `algebra_phi` 模板实现。
语言: python
"""

def phi(n):
    """returns phi(x) for all x <= n"""
    sieve = [i if i & 1 else i // 2 for i in range(n + 1)]
    for i in range(3, n + 1, 2):
        if sieve[i] == i:
            for j in range(i, n + 1, i):
                sieve[j] = (sieve[j] // i) * (i - 1)

    return sieve
