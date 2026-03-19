"""
模板名：字符串滚动哈希
适用场景：
- 快速比较子串是否相等
- 子串去重 / 枚举
注意事项：
- 实战中建议双哈希或结合原串校验，降低冲突风险
"""

from __future__ import annotations

BASE = 911382323
MOD = 1_000_000_007


def build_hash(text: str) -> tuple[list[int], list[int]]:
    prefix = [0] * (len(text) + 1)
    power = [1] * (len(text) + 1)
    for index, ch in enumerate(text):
        prefix[index + 1] = (prefix[index] * BASE + ord(ch)) % MOD
        power[index + 1] = (power[index] * BASE) % MOD
    return prefix, power


def substring_hash(prefix: list[int], power: list[int], left: int, right: int) -> int:
    return (prefix[right] - prefix[left] * power[right - left]) % MOD
