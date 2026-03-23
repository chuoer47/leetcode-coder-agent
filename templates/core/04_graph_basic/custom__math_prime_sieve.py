"""
[模板元信息 v1]
模板ID: 04_graph_basic_custom_math_prime_sieve
模板名: custom__math_prime_sieve
所属类别: 04_graph_basic
来源: custom
来源相对路径: core/math/prime_sieve.py
语言: python
"""

from __future__ import annotations


def sieve(limit: int) -> list[int]:
    if limit < 2:
        return []
    is_prime = [True] * (limit + 1)
    is_prime[0] = False
    is_prime[1] = False
    for i in range(2, int(limit**0.5) + 1):
        if not is_prime[i]:
            continue
        start = i * i
        is_prime[start : limit + 1 : i] = [False] * (((limit - start) // i) + 1)
    return [i for i, flag in enumerate(is_prime) if flag]
