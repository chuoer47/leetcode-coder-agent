"""
[模板元信息 v1]
模板ID: 07_string_algorithms_custom_strings_z_function
模板名: custom__strings_z_function
所属类别: 07_string_algorithms
来源: custom
来源相对路径: core/strings/z_function.py
语言: python
"""

from __future__ import annotations


def z_function(text: str) -> list[int]:
    n = len(text)
    z = [0] * n
    left = 0
    right = 0
    for index in range(1, n):
        if index <= right:
            z[index] = min(right - index + 1, z[index - left])
        while index + z[index] < n and text[z[index]] == text[index + z[index]]:
            z[index] += 1
        if index + z[index] - 1 > right:
            left = index
            right = index + z[index] - 1
    return z
