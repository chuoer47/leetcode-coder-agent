"""
模板名：质数筛
适用场景：批量质数判断、预处理素数表。
复杂度：O(n log log n)。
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
