"""兼容层：LeetCode 拉题与归一化接口。

实际业务逻辑已迁移到 `leetcode_core.sync`。
"""

from leetcode_core.sync import (
    LeetCodeCacheResult,
    extract_leetcode_slug,
    fetch_leetcode_cn_question,
    fetch_normalize_and_cache,
    normalize_leetcode_cn_question,
)

__all__ = [
    "LeetCodeCacheResult",
    "extract_leetcode_slug",
    "fetch_leetcode_cn_question",
    "fetch_normalize_and_cache",
    "normalize_leetcode_cn_question",
]
