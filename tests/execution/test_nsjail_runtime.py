from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

from multi_agent.model import TestCase as LcTestCase
from execution.runners.code_runner import run_python_solution
from execution.sandbox.runner import run_python_file
from execution.runners.test_script_runner import execute_test_generator_script


class _NsJailSettings:
    sandbox_backend = "nsjail"
    sandbox_nsjail_path = os.getenv("MA_SANDBOX_NSJAIL_PATH", shutil.which("nsjail") or "nsjail")
    sandbox_memory_limit_mb = 256
    sandbox_max_cpus = 1
    sandbox_max_processes = 64
    sandbox_max_open_files = 64
    sandbox_disable_network = True
    sandbox_rootless_compat = True
    sandbox_uid = 65534
    sandbox_gid = 65534


@pytest.mark.skipif(not Path(_NsJailSettings.sandbox_nsjail_path).exists(), reason="nsjail 未安装")
def test_run_python_file_with_nsjail(tmp_path: Path) -> None:
    script = tmp_path / "ok.py"
    script.write_text("print('ok')\n", encoding="utf-8")

    result = run_python_file(
        script_path=script,
        timeout_seconds=2,
        settings=_NsJailSettings(),
        cwd=tmp_path,
    )
    assert result.backend == "nsjail"
    assert result.returncode == 0
    assert result.stdout.strip() == "ok"


@pytest.mark.skipif(not Path(_NsJailSettings.sandbox_nsjail_path).exists(), reason="nsjail 未安装")
def test_run_python_solution_with_nsjail() -> None:
    code = "def add(a: int, b: int) -> int:\n    return a + b\n"
    tests = [
        LcTestCase(input={"a": 1, "b": 2}, expected=3),
        LcTestCase(input={"a": 3, "b": 5}, expected=8),
    ]
    result = run_python_solution(
        code=code,
        function_name="add",
        tests=tests,
        timeout_seconds=3,
        settings=_NsJailSettings(),
    )
    assert result.all_passed


@pytest.mark.skipif(not Path(_NsJailSettings.sandbox_nsjail_path).exists(), reason="nsjail 未安装")
def test_run_test_generator_script_with_nsjail(tmp_path: Path) -> None:
    script = tmp_path / "gen.py"
    script.write_text(
        "import json\n"
        "print(json.dumps([{'input': {'x': 1}, 'expected': 2}], ensure_ascii=False))\n",
        encoding="utf-8",
    )
    result = execute_test_generator_script(script, timeout_seconds=3, settings=_NsJailSettings())
    assert result.error is None
    assert len(result.tests) == 1
    assert result.tests[0]["expected"] == 2
