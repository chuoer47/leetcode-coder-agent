"""
模板名：记忆化 DFS
适用场景：
- 状态图天然适合递归展开
- 子问题重复明显
注意事项：
- 状态必须可哈希
- 注意递归边界和非法状态的返回值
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
