from __future__ import annotations

from pathlib import Path

from execution.test_script_runner import execute_test_generator_script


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


def test_run_test_generator_script_ok(tmp_path: Path) -> None:
    script = tmp_path / "gen.py"
    script.write_text(
        "import json\n"
        "print(json.dumps([{'input': {'a': 1}, 'expected': 2}], ensure_ascii=False))\n",
        encoding="utf-8",
    )

    result = execute_test_generator_script(script, timeout_seconds=2, settings=_ProcessSettings())
    assert result.error is None
    assert len(result.tests) == 1
    assert result.tests[0]["input"] == {"a": 1}


def test_run_test_generator_script_timeout(tmp_path: Path) -> None:
    script = tmp_path / "slow.py"
    script.write_text("import time\ntime.sleep(2)\n", encoding="utf-8")

    result = execute_test_generator_script(script, timeout_seconds=0.1, settings=_ProcessSettings())
    assert result.tests == []
    assert result.error is not None
    assert result.error.error_type == "timeout"


def test_run_test_generator_script_sandbox_config_error(tmp_path: Path) -> None:
    script = tmp_path / "ok.py"
    script.write_text("print('[]')\n", encoding="utf-8")

    result = execute_test_generator_script(script, timeout_seconds=2, settings=_MissingNsJailSettings())
    assert result.tests == []
    assert result.error is not None
    assert result.error.error_type == "sandbox_config"
