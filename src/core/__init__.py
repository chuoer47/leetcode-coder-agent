"""LeetCode core domain package.

该包承载 LeetCode 拉题、归一化、提交流程等核心业务逻辑。
上层应用（CLI/WebUI/Orchestrator）通过调用该包实现功能。

contest_sync 模块不在此处导出，直接从 core.contest_sync 导入。
"""

from .submit import (
    PreparedSubmission,
    build_confirm_token,
    build_leetcode_submission_code,
    check_leetcode_cn_submission,
    extract_csrf_from_cookie,
    prepare_submission_from_output,
    submit_leetcode_cn_solution,
)
from .sync import (
    LeetCodeCacheResult,
    extract_leetcode_slug,
    fetch_leetcode_cn_question,
    fetch_normalize_and_cache,
    normalize_leetcode_cn_question,
)

__all__ = [
    "LeetCodeCacheResult",
    "PreparedSubmission",
    "build_confirm_token",
    "build_leetcode_submission_code",
    "check_leetcode_cn_submission",
    "extract_csrf_from_cookie",
    "extract_leetcode_slug",
    "fetch_leetcode_cn_question",
    "fetch_normalize_and_cache",
    "normalize_leetcode_cn_question",
    "prepare_submission_from_output",
    "submit_leetcode_cn_solution",
]
