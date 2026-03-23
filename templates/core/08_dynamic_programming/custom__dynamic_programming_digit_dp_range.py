"""
[模板元信息 v1]
模板ID: 08_dynamic_programming_custom_dynamic_programming_digit_dp_range
模板名: custom__dynamic_programming_digit_dp_range
所属类别: 08_dynamic_programming
来源: custom
来源相对路径: core/dynamic_programming/digit_dp_range.py
语言: python
"""

from __future__ import annotations

from functools import lru_cache


def count_numbers_with_exact_k_zeros(low: int, high: int, target_zeros: int) -> int:
    low_digits = list(map(int, str(low)))
    high_digits = list(map(int, str(high)))
    n = len(high_digits)
    diff = n - len(low_digits)

    @lru_cache(maxsize=None)
    def dfs(index: int, zero_count: int, limit_low: bool, limit_high: bool) -> int:
        if zero_count > target_zeros:
            return 0
        if index == n:
            return int(zero_count == target_zeros)

        lo = low_digits[index - diff] if limit_low and index >= diff else 0
        hi = high_digits[index] if limit_high else 9
        answer = 0
        start = lo
        if limit_low and index < diff:
            answer += dfs(index + 1, zero_count, True, False)
            start = 1
        for digit in range(start, hi + 1):
            answer += dfs(
                index + 1,
                zero_count + int(digit == 0),
                limit_low and digit == lo,
                limit_high and digit == hi,
            )
        return answer

    return dfs(0, 0, True, True)
