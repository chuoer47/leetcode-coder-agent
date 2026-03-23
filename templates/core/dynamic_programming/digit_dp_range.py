"""
模板名：数位 DP
适用场景：统计区间内满足按位约束的数字个数。
复杂度：状态数通常为 O(位数 * 状态维度)。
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
