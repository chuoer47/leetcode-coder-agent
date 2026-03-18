"""LeetCode core domain package.

该包承载 LeetCode 拉题、归一化、提交流程等核心业务逻辑。
上层应用（CLI/WebUI/Orchestrator）通过调用该包实现功能。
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
from .contest_sync import (
    build_recent_regular_contest_manifest,
    fetch_contest_info_and_cache,
    fetch_leetcode_cn_contest,
    fetch_recent_regular_contests,
    find_latest_regular_contest_number,
)
from .sync import (
    LeetCodeCacheResult,
    extract_leetcode_slug,
    fetch_leetcode_cn_question,
    fetch_normalize_and_cache,
    normalize_leetcode_cn_question,
)
from .model import ContestCacheResult, ContestInfo, ContestQuestionRef

__all__ = [
    "build_recent_regular_contest_manifest",
    "ContestCacheResult",
    "ContestInfo",
    "ContestQuestionRef",
    "LeetCodeCacheResult",
    "PreparedSubmission",
    "build_confirm_token",
    "build_leetcode_submission_code",
    "check_leetcode_cn_submission",
    "extract_csrf_from_cookie",
    "extract_leetcode_slug",
    "fetch_contest_info_and_cache",
    "fetch_leetcode_cn_contest",
    "fetch_leetcode_cn_question",
    "fetch_normalize_and_cache",
    "fetch_recent_regular_contests",
    "find_latest_regular_contest_number",
    "normalize_leetcode_cn_question",
    "prepare_submission_from_output",
    "submit_leetcode_cn_solution",
]
