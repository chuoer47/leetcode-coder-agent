"""
[模板元信息 v1]
模板ID: 07_string_algorithms_custom_strings_rolling_hash
模板名: custom__strings_rolling_hash
所属类别: 07_string_algorithms
来源: custom
来源相对路径: core/strings/rolling_hash.py
语言: python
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
