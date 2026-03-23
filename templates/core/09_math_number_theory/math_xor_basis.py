"""
[模板元信息 v1]
模板名: math_xor_basis
所属类别: 09_math_number_theory
说明: 用于数学与数论相关题目的 `math_xor_basis` 模板实现。
语言: python
"""

from __future__ import annotations


class XorBasis:
    def __init__(self, bits: int = 60) -> None:
        self.base = [0] * bits

    def insert(self, value: int) -> None:
        while value:
            bit = value.bit_length() - 1
            if self.base[bit] == 0:
                self.base[bit] = value
                return
            value ^= self.base[bit]

    def max_xor(self) -> int:
        answer = 0
        for bit in range(len(self.base) - 1, -1, -1):
            answer = max(answer, answer ^ self.base[bit])
        return answer
