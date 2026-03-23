"""
[模板元信息 v1]
模板ID: 09_math_number_theory_pyrival_pyrival_algebra_phi
模板名: pyrival__pyrival_algebra_phi
所属类别: 09_math_number_theory
来源: pyrival
来源相对路径: vendor/pyrival/algebra/phi.py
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
