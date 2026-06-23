from __future__ import annotations

from execution.runners.duel_runner import run_duel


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


def test_run_duel_all_pass() -> None:
    result = run_duel(
        candidate_code="def solve(x: int) -> int:\n    return x * 2\n",
        oracle_code="def solve(x: int) -> int:\n    return x + x\n",
        function_name="solve",
        cases=[{"x": 1}, {"x": 2}, {"x": 9}],
        timeout_seconds=2,
        settings=_ProcessSettings(),
    )
    assert result.runtime_error_type == ""
    assert result.total == 3
    assert result.mismatch_total == 0
    assert result.all_passed is True


def test_run_duel_output_mismatch_with_top_k() -> None:
    result = run_duel(
        candidate_code="def solve(x: int) -> int:\n    return x * 3\n",
        oracle_code="def solve(x: int) -> int:\n    return x * 2\n",
        function_name="solve",
        cases=[{"x": 1}, {"x": 2}, {"x": 3}, {"x": 4}],
        top_k=2,
        timeout_seconds=2,
        settings=_ProcessSettings(),
    )
    assert result.runtime_error_type == ""
    assert result.total == 4
    assert result.mismatch_total == 4
    assert len(result.mismatches) == 2
    assert result.mismatches[0].error_type == "output_mismatch"


def test_run_duel_supports_typing_list_without_import() -> None:
    result = run_duel(
        candidate_code="def solve(nums: List[int]) -> int:\n    return sum(nums)\n",
        oracle_code="def solve(nums: List[int]) -> int:\n    return sum(nums)\n",
        function_name="solve",
        cases=[{"nums": [1, 2, 3]}, {"nums": [5]}, {"nums": []}],
        timeout_seconds=2,
        settings=_ProcessSettings(),
    )
    assert result.runtime_error_type == ""
    assert result.all_passed is True
    assert result.mismatch_total == 0


def test_run_duel_handles_compile_error() -> None:
    result = run_duel(
        candidate_code="def solve(x: int) -> int\n    return x * 2\n",
        oracle_code="def solve(x: int) -> int:\n    return x * 2\n",
        function_name="solve",
        cases=[{"x": 1}],
        timeout_seconds=2,
        settings=_ProcessSettings(),
    )
    assert result.runtime_error_type == "runtime"
    assert result.failed == 1
