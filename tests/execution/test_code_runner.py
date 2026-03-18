from leetcode_multi_agent.model import TestCase as LTestCase
from execution.code_runner import run_python_solution


class _ProcessSettings:
    sandbox_backend = "process"
    sandbox_nsjail_path = "nsjail"
    sandbox_memory_limit_mb = 128
    sandbox_max_cpus = 1
    sandbox_max_processes = 32
    sandbox_max_open_files = 64
    sandbox_disable_network = True
    sandbox_uid = 65534
    sandbox_gid = 65534


class _MissingNsJailSettings(_ProcessSettings):
    sandbox_backend = "nsjail"
    sandbox_nsjail_path = "__missing_nsjail__"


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
    assert result.runtime_error_type == ""


def test_code_runner_supports_typing_list_without_import() -> None:
    code = "def length(nums: List[int]) -> int:\n    return len(nums)\n"
    tests = [LTestCase(input={"nums": [1, 2, 3]}, expected=3)]
    result = run_python_solution(code=code, function_name="length", tests=tests)
    assert result.runtime_error_type == ""
    assert result.all_passed


def test_code_runner_timeout_error_type() -> None:
    code = (
        "import time\n"
        "def add(a: int, b: int) -> int:\n"
        "    time.sleep(1)\n"
        "    return a + b\n"
    )
    tests = [LTestCase(input={"a": 1, "b": 2}, expected=3)]
    result = run_python_solution(
        code=code,
        function_name="add",
        tests=tests,
        timeout_seconds=0.1,
        settings=_ProcessSettings(),
    )
    assert result.runtime_error_type == "timeout"
    assert result.runtime_error != ""


def test_code_runner_sandbox_config_error_type() -> None:
    code = "def add(a: int, b: int) -> int:\n    return a + b\n"
    tests = [LTestCase(input={"a": 1, "b": 2}, expected=3)]
    result = run_python_solution(
        code=code,
        function_name="add",
        tests=tests,
        timeout_seconds=0.5,
        settings=_MissingNsJailSettings(),
    )
    assert result.runtime_error_type == "sandbox_config"
    assert "Sandbox config error" in result.runtime_error
