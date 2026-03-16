"""兼容层：LeetCode 半自动提交接口。

实际业务逻辑已迁移到 `leetcode_core.submit`。
"""

from leetcode_core.submit import (
    PreparedSubmission,
    build_confirm_token,
    build_leetcode_submission_code,
    check_leetcode_cn_submission,
    extract_csrf_from_cookie,
    prepare_submission_from_output,
    submit_leetcode_cn_solution,
)

__all__ = [
    "PreparedSubmission",
    "build_confirm_token",
    "build_leetcode_submission_code",
    "check_leetcode_cn_submission",
    "extract_csrf_from_cookie",
    "prepare_submission_from_output",
    "submit_leetcode_cn_solution",
]
