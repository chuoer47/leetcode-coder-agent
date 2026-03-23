"""
模板名：异或线性基
适用场景：最大异或值、判断线性无关。
复杂度：单次插入 O(bit)。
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
