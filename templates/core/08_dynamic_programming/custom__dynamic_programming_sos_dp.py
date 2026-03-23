"""
[模板元信息 v1]
模板ID: 08_dynamic_programming_custom_dynamic_programming_sos_dp
模板名: custom__dynamic_programming_sos_dp
所属类别: 08_dynamic_programming
来源: custom
来源相对路径: core/dynamic_programming/sos_dp.py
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
