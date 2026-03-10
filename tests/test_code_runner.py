from leetcode_multi_agent.models import TestCase as LTestCase
from leetcode_multi_agent.tools.code_runner import run_python_solution


def test_code_runner_pass() -> None:
    code = """def add(a: int, b: int) -> int:\n    return a + b\n"""
    tests = [
        LTestCase(input={"a": 1, "b": 2}, expected=3),
        LTestCase(input={"a": -3, "b": 5}, expected=2),
    ]
    result = run_python_solution(code=code, function_name="add", tests=tests)
    assert result.all_passed


def test_code_runner_fail() -> None:
    code = """def add(a: int, b: int) -> int:\n    return a - b\n"""
    tests = [LTestCase(input={"a": 1, "b": 2}, expected=3)]
    result = run_python_solution(code=code, function_name="add", tests=tests)
    assert not result.all_passed
    assert result.failed_count == 1
