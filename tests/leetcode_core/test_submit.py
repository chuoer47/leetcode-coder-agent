import json

from leetcode_core.submit import (
    build_confirm_token,
    build_leetcode_submission_code,
    extract_csrf_from_cookie,
    prepare_submission_from_output,
)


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


def test_build_submission_code_wraps_alias_top_level_function() -> None:
    code = "def two_sum(nums, target):\n    return [0, 1]\n"
    wrapped = build_leetcode_submission_code(
        code,
        function_name="twoSum",
        source_function_names=["two_sum"],
    )
    assert "def twoSum(self, nums, target):" in wrapped
    assert "return two_sum(nums, target)" in wrapped


def test_build_submission_code_preserves_varargs_wrapper() -> None:
    code = "def two_sum(*args, **kwargs):\n    return args or kwargs\n"
    wrapped = build_leetcode_submission_code(
        code,
        function_name="twoSum",
        source_function_names=["two_sum"],
    )
    assert "def twoSum(self, *args, **kwargs):" in wrapped
    assert "return two_sum(*args, **kwargs)" in wrapped


def test_build_submission_code_wraps_alias_solution_method() -> None:
    code = "class Solution:\n    def two_sum(self, nums, target):\n        return [0, 1]\n"
    wrapped = build_leetcode_submission_code(
        code,
        function_name="twoSum",
        source_function_names=["two_sum"],
    )
    assert "_LeetCodeSolutionOriginal = Solution" in wrapped
    assert "def twoSum(self, nums, target):" in wrapped
    assert "return super().two_sum(nums, target)" in wrapped


def test_prepare_submission_prefers_canonical_function_name(tmp_path, monkeypatch) -> None:
    output_dir = tmp_path / "run"
    output_dir.mkdir()
    (output_dir / "solution.py").write_text("def two_sum(nums, target):\n    return [0, 1]\n", encoding="utf-8")
    (output_dir / "run_summary.json").write_text(
        json.dumps(
            {
                "problem": {
                    "slug": "two-sum",
                    "function_name": "two_sum",
                }
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    monkeypatch.setattr(
        "leetcode_core.submit.fetch_leetcode_cn_question",
        lambda slug, timeout_seconds, event_logger: {
            "questionId": "1",
            "translatedTitle": "两数之和",
            "metaData": json.dumps({"name": "twoSum"}, ensure_ascii=False),
            "codeSnippets": [],
        },
    )

    prepared = prepare_submission_from_output(output_dir, url_or_slug="two-sum")

    assert prepared.function_name == "twoSum"
    assert "def twoSum(self, nums, target):" in prepared.typed_code
    assert "return two_sum(nums, target)" in prepared.typed_code
