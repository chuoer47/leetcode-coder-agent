from __future__ import annotations

from pathlib import Path

import pytest

from execution.sandbox.runner import (
    SandboxConfigError,
    build_command,
    policy_from_settings,
    resolve_backend,
    resolve_backend_info,
    run_command,
    run_python_file,
)
from execution.sandbox.policy import SandboxPolicy


class _DummySettings:
    sandbox_backend = "process"
    sandbox_nsjail_path = "nsjail"
    sandbox_memory_limit_mb = 128
    sandbox_max_cpus = 2
    sandbox_max_processes = 32
    sandbox_max_open_files = 64
    sandbox_disable_network = True
    sandbox_rootless_compat = True
    sandbox_uid = 65534
    sandbox_gid = 65534


class _FailOnDegradeSettings(_DummySettings):
    sandbox_backend = "auto"
    sandbox_nsjail_path = "__missing_nsjail__"
    sandbox_fail_on_degrade = True


def test_policy_from_settings() -> None:
    policy = policy_from_settings(_DummySettings())
    assert policy.backend == "process"
    assert policy.memory_limit_mb == 128
    assert policy.max_cpus == 2


def test_resolve_backend_auto_without_nsjail(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("execution.sandbox.runner._resolve_nsjail_binary", lambda _path: None)
    backend = resolve_backend(SandboxPolicy(backend="auto", nsjail_path="nsjail"))
    assert backend == "process"


def test_resolve_backend_auto_marks_degrade(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("execution.sandbox.runner._resolve_nsjail_binary", lambda _path: None)
    backend, degraded, reason = resolve_backend_info(SandboxPolicy(backend="auto", nsjail_path="nsjail"))
    assert backend == "process"
    assert degraded is True
    assert "nsjail not found" in reason


def test_resolve_backend_auto_fail_on_degrade(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("execution.sandbox.runner._resolve_nsjail_binary", lambda _path: None)
    with pytest.raises(SandboxConfigError, match="sandbox degrade blocked"):
        resolve_backend_info(
            SandboxPolicy(
                backend="auto",
                nsjail_path="nsjail",
                fail_on_degrade=True,
            )
        )


def test_resolve_backend_nsjail_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("execution.sandbox.runner._resolve_nsjail_binary", lambda _path: None)
    with pytest.raises(SandboxConfigError):
        resolve_backend(SandboxPolicy(backend="nsjail", nsjail_path="nsjail"))


def test_build_command_nsjail_rootless() -> None:
    policy = SandboxPolicy(
        backend="nsjail",
        nsjail_path="/usr/bin/nsjail",
        memory_limit_mb=256,
        max_cpus=1,
        max_processes=64,
        max_open_files=64,
        disable_network=True,
        rootless_compat=True,
        uid=65534,
        gid=65534,
    )
    script = Path("/tmp/sandbox_case.py")
    cmd = build_command(
        backend="nsjail",
        script_path=script,
        args=["--hello", "world"],
        timeout_seconds=9.5,
        policy=policy,
        cwd=Path("/tmp"),
    )

    joined = " ".join(cmd)
    assert cmd[0] == "/usr/bin/nsjail"
    assert "--time_limit 10" in joined
    assert "--rlimit_as 256" in joined
    assert "--disable_clone_newns" in joined
    assert "--disable_clone_newnet" in joined
    assert "--disable_clone_newuts" in joined
    assert "--disable_proc" in joined
    assert "--chroot /" not in joined
    assert " -- " in joined


def test_build_command_nsjail_strict() -> None:
    policy = SandboxPolicy(
        backend="nsjail",
        nsjail_path="/usr/bin/nsjail",
        memory_limit_mb=256,
        max_cpus=1,
        max_processes=64,
        max_open_files=64,
        disable_network=True,
        rootless_compat=False,
        uid=65534,
        gid=65534,
    )
    script = Path("/tmp/sandbox_case.py")
    cmd = build_command(
        backend="nsjail",
        script_path=script,
        args=[],
        timeout_seconds=3,
        policy=policy,
        cwd=Path("/tmp"),
    )
    joined = " ".join(cmd)
    assert "--chroot /" in joined
    assert "--iface_no_lo" in joined


def test_run_python_file_process_success(tmp_path: Path) -> None:
    script_path = tmp_path / "ok.py"
    script_path.write_text("print('ok')\n", encoding="utf-8")

    result = run_python_file(
        script_path=script_path,
        timeout_seconds=2,
        settings=_DummySettings(),
    )
    assert result.backend == "process"
    assert result.returncode == 0
    assert result.stdout.strip() == "ok"
    assert result.elapsed_ms >= 0


def test_run_python_file_process_timeout(tmp_path: Path) -> None:
    script_path = tmp_path / "hang.py"
    script_path.write_text("import time\ntime.sleep(2)\n", encoding="utf-8")

    result = run_python_file(
        script_path=script_path,
        timeout_seconds=0.2,
        settings=_DummySettings(),
    )
    assert result.backend == "process"
    assert result.timed_out is True
    assert result.returncode == 124


def test_run_command_process_success(tmp_path: Path) -> None:
    result = run_command(
        command=["pwd"],
        timeout_seconds=2.0,
        settings=_DummySettings(),
        cwd=tmp_path,
    )
    assert result.backend == "process"
    assert result.returncode == 0
    assert str(tmp_path) in result.stdout.strip()


def test_run_command_auto_degrade_fields(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr("execution.sandbox.runner._resolve_nsjail_binary", lambda _path: None)
    policy = SandboxPolicy(backend="auto", nsjail_path="__missing_nsjail__")
    result = run_command(
        command=["pwd"],
        timeout_seconds=2.0,
        policy=policy,
        cwd=tmp_path,
    )
    assert result.backend == "process"
    assert result.returncode == 0
    assert result.sandbox_degraded is True
    assert "nsjail not found" in result.degrade_reason


def test_policy_from_settings_reads_fail_on_degrade() -> None:
    policy = policy_from_settings(_FailOnDegradeSettings())
    assert policy.fail_on_degrade is True
