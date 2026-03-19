"""
模板名：SOS DP
适用场景：按位枚举子集和/超集信息。
复杂度：O(n * 2^n)。
"""

from __future__ import annotations


def sos_subset(values: list[int], bits: int) -> list[int]:
    result = values[:]
    for bit in range(bits):
        mask_bit = 1 << bit
        for mask in range(1 << bits):
            if mask & mask_bit:
                result[mask] += result[mask ^ mask_bit]
    return result


def sos_superset(values: list[int], bits: int) -> list[int]:
    result = values[:]
    for bit in range(bits):
        mask_bit = 1 << bit
        for mask in range(1 << bits):
            if not (mask & mask_bit):
                result[mask] += result[mask | mask_bit]
    return result
