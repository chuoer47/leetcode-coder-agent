from leetcode_core.submit import build_confirm_token, build_leetcode_submission_code, extract_csrf_from_cookie


def test_extract_csrf_from_cookie() -> None:
    cookie = "foo=bar; csrftoken=abc123; session=xyz"
    assert extract_csrf_from_cookie(cookie) == "abc123"


def test_build_confirm_token_is_stable() -> None:
    a = build_confirm_token(slug="two-sum", question_id="1", typed_code="print(1)")
    b = build_confirm_token(slug="two-sum", question_id="1", typed_code="print(1)")
    assert a == b


def test_build_submission_code_wraps_top_level_function() -> None:
    code = "def twoSum(nums, target):\n    return [0, 1]\n"
    wrapped = build_leetcode_submission_code(code, function_name="twoSum")
    assert "class Solution:" in wrapped
    assert "def twoSum(self, nums, target):" in wrapped


def test_build_submission_code_keeps_existing_solution_method() -> None:
    code = "class Solution:\n    def twoSum(self, nums, target):\n        return [0, 1]\n"
    wrapped = build_leetcode_submission_code(code, function_name="twoSum")
    assert wrapped.strip() == code.strip()
