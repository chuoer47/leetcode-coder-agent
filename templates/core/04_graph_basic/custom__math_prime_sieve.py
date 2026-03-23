"""
[模板元信息 v1]
模板名: math_prime_sieve
所属类别: 04_graph_basic
说明: Prim 模板，用于最小生成树构建。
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
