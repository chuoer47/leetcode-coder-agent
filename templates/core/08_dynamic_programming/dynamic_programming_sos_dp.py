"""
[模板元信息 v1]
模板名: dynamic_programming_sos_dp
所属类别: 08_dynamic_programming
说明: 动态规划模板，用于多阶段状态转移求解。
语言: python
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
