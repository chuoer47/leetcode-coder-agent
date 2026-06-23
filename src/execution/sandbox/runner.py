from __future__ import annotations

import math
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from ..model import SandboxExecResult, SandboxPolicy
from .policy import sandbox_policy_from_settings


_VALID_BACKENDS = {"auto", "process", "nsjail"}


class SandboxConfigError(RuntimeError):
    pass


def policy_from_settings(settings: Any | None = None) -> SandboxPolicy:
    return sandbox_policy_from_settings(settings)


def _resolve_nsjail_binary(path_value: str) -> str | None:
    raw = (path_value or "nsjail").strip()
    if not raw:
        raw = "nsjail"

    # 1) user provided absolute/relative path
    p = Path(raw)
    if p.exists() and p.is_file():
        return str(p.resolve())

    # 2) PATH lookup
    found = shutil.which(raw)
    if found:
        return found

    # 3) side-by-side with current python executable
    near_python = Path(sys.executable).resolve().parent / raw
    if near_python.exists() and near_python.is_file():
        return str(near_python)

    return None


def resolve_backend(policy: SandboxPolicy) -> str:
    backend, _, _ = resolve_backend_info(policy)
    return backend


def resolve_backend_info(policy: SandboxPolicy) -> tuple[str, bool, str]:
    backend = (policy.backend or "auto").strip().lower()
    if backend not in _VALID_BACKENDS:
        raise SandboxConfigError(f"Unsupported sandbox backend: {policy.backend}")

    if backend == "process":
        return "process", False, ""

    nsjail_available = _resolve_nsjail_binary(policy.nsjail_path) is not None
    if backend == "nsjail":
        if not nsjail_available:
            raise SandboxConfigError(f"nsjail not found: {policy.nsjail_path}")
        return "nsjail", False, ""

    # auto
    if nsjail_available:
        return "nsjail", False, ""
    reason = f"nsjail not found: {policy.nsjail_path}"
    if bool(getattr(policy, "fail_on_degrade", False)):
        raise SandboxConfigError(f"sandbox degrade blocked: {reason}")
    return "process", True, reason


def build_command(
    backend: str,
    script_path: Path,
    args: list[str],
    timeout_seconds: float,
    policy: SandboxPolicy,
    cwd: Path,
) -> list[str]:
    script_abs = str(script_path.resolve())
    python_cmd = [sys.executable, script_abs, *args]
    return build_exec_command(
        backend=backend,
        command=python_cmd,
        timeout_seconds=timeout_seconds,
        policy=policy,
        cwd=cwd,
    )


def _build_nsjail_prefix(
    policy: SandboxPolicy,
    *,
    timeout_seconds: float,
    cwd: Path,
) -> list[str]:
    wall_time = max(1, int(math.ceil(timeout_seconds)))
    cpu_limit = max(1, wall_time)

    cmd = [
        _resolve_nsjail_binary(policy.nsjail_path) or policy.nsjail_path,
        "-Mo",
        "--quiet",
        "--time_limit",
        str(wall_time),
        "--max_cpus",
        str(policy.max_cpus),
        "--rlimit_as",
        str(policy.memory_limit_mb),
        "--rlimit_cpu",
        str(cpu_limit),
        "--rlimit_nproc",
        str(policy.max_processes),
        "--rlimit_nofile",
        str(policy.max_open_files),
        "--disable_proc",
        "--cwd",
        str(cwd.resolve()),
        "--user",
        str(policy.uid),
        "--group",
        str(policy.gid),
    ]
    if policy.rootless_compat:
        # Rootless 环境常见限制：mount/sethostname/iface_up 无权限。
        # 兼容模式下关闭相关 namespace 能力，保证 nsjail 可落地执行。
        cmd.extend(
            [
                "--disable_clone_newns",
                "--disable_clone_newnet",
                "--disable_clone_newuts",
            ]
        )
    else:
        cmd.extend(["--chroot", "/"])
        if policy.disable_network:
            cmd.append("--iface_no_lo")
    return cmd


def build_exec_command(
    backend: str,
    command: list[str],
    timeout_seconds: float,
    policy: SandboxPolicy,
    cwd: Path,
) -> list[str]:
    if backend == "process":
        return list(command)
    return [
        *_build_nsjail_prefix(policy, timeout_seconds=timeout_seconds, cwd=cwd),
        "--",
        *command,
    ]


def run_command(
    command: list[str],
    timeout_seconds: float = 8.0,
    policy: SandboxPolicy | None = None,
    settings: Any | None = None,
    cwd: Path | None = None,
    input_text: str | None = None,
) -> SandboxExecResult:
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be > 0")
    if not command:
        raise ValueError("command 不能为空")

    active_policy = policy or policy_from_settings(settings)
    backend, sandbox_degraded, degrade_reason = resolve_backend_info(active_policy)
    working_dir = (cwd or Path.cwd()).resolve()
    run_cmd = build_exec_command(
        backend=backend,
        command=command,
        timeout_seconds=timeout_seconds,
        policy=active_policy,
        cwd=working_dir,
    )

    return _run_subprocess(
        command=run_cmd,
        timeout_seconds=timeout_seconds,
        cwd=working_dir,
        backend=backend,
        input_text=input_text,
        sandbox_degraded=sandbox_degraded,
        degrade_reason=degrade_reason,
    )


def run_python_file(
    script_path: Path,
    args: list[str] | None = None,
    timeout_seconds: float = 8.0,
    policy: SandboxPolicy | None = None,
    settings: Any | None = None,
    cwd: Path | None = None,
    input_text: str | None = None,
) -> SandboxExecResult:
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be > 0")

    script = script_path.resolve()
    if not script.exists():
        raise FileNotFoundError(f"script not found: {script}")

    active_policy = policy or policy_from_settings(settings)
    backend, sandbox_degraded, degrade_reason = resolve_backend_info(active_policy)
    working_dir = (cwd or script.parent).resolve()
    command = build_command(
        backend=backend,
        script_path=script,
        args=args or [],
        timeout_seconds=timeout_seconds,
        policy=active_policy,
        cwd=working_dir,
    )

    return _run_subprocess(
        command=command,
        timeout_seconds=timeout_seconds,
        cwd=working_dir,
        backend=backend,
        input_text=input_text,
        sandbox_degraded=sandbox_degraded,
        degrade_reason=degrade_reason,
    )


def _run_subprocess(
    *,
    command: list[str],
    timeout_seconds: float,
    cwd: Path,
    backend: str,
    input_text: str | None,
    sandbox_degraded: bool,
    degrade_reason: str,
) -> SandboxExecResult:
    started = time.perf_counter()
    try:
        proc = subprocess.run(
            command,
            text=True,
            input=input_text,
            capture_output=True,
            timeout=timeout_seconds,
            check=False,
            cwd=cwd,
        )
        elapsed_ms = (time.perf_counter() - started) * 1000
        return SandboxExecResult(
            backend=backend,
            command=command,
            returncode=proc.returncode,
            stdout=proc.stdout or "",
            stderr=proc.stderr or "",
            elapsed_ms=elapsed_ms,
            timed_out=False,
            sandbox_degraded=sandbox_degraded,
            degrade_reason=degrade_reason,
        )
    except subprocess.TimeoutExpired as exc:
        elapsed_ms = (time.perf_counter() - started) * 1000
        return SandboxExecResult(
            backend=backend,
            command=command,
            returncode=124,
            stdout=exc.stdout or "",
            stderr=exc.stderr or "",
            elapsed_ms=elapsed_ms,
            timed_out=True,
            sandbox_degraded=sandbox_degraded,
            degrade_reason=degrade_reason,
        )
