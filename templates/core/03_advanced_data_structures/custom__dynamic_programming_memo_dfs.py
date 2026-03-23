"""
[模板元信息 v1]
模板名: dynamic_programming_memo_dfs
所属类别: 03_advanced_data_structures
说明: DFS 模板，用于图/树遍历、回溯与状态搜索。
语言: python
"""

from __future__ import annotations

from functools import lru_cache



def max_path_sum(nums: list[int]) -> int:
    @lru_cache(maxsize=None)
    def dfs(index: int) -> int:
        if index >= len(nums):
            return 0
        take = nums[index] + dfs(index + 2)
        skip = dfs(index + 1)
        return max(take, skip)

    return dfs(0)
