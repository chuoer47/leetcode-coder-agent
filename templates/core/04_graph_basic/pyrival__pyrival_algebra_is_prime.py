"""
[模板元信息 v1]
模板ID: 04_graph_basic_pyrival_pyrival_algebra_is_prime
模板名: pyrival__pyrival_algebra_is_prime
所属类别: 04_graph_basic
来源: pyrival
来源相对路径: vendor/pyrival/algebra/is_prime.py
语言: python
"""

def is_prime(n):
    """returns True if n is prime else False"""
    if n < 5 or n & 1 == 0 or n % 3 == 0:
        return 2 <= n <= 3
    s = ((n - 1) & (1 - n)).bit_length() - 1
    d = n >> s
    for a in [2, 325, 9375, 28178, 450775, 9780504, 1795265022]:
        p = pow(a, d, n)
        if p == 1 or p == n - 1 or a % n == 0:
            continue
        for _ in range(s):
            p = (p * p) % n
            if p == n - 1:
                break
        else:
            return False
    return True
