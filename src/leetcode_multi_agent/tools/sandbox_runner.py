from __future__ import annotations

import math
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any


_VALID_BACKENDS = {"auto", "process", "nsjail"}


@dataclass
class SandboxPolicy:
    backend: str = "auto"
    nsjail_path: str = "nsjail"
    memory_limit_mb: int = 256
    max_cpus: int = 1
    max_processes: int = 64
    max_open_files: int = 64
    disable_network: bool = True
    uid: int = 65534
    gid: int = 65534
    rootless_compat: bool = True


@dataclass
class SandboxExecResult:
    backend: str
    command: list[str]
    returncode: int
    stdout: str
    stderr: str
    elapsed_ms: float
    timed_out: bool = False


class SandboxConfigError(RuntimeError):
    pass


def policy_from_settings(settings: Any | None = None) -> SandboxPolicy:
    if settings is None:
        return SandboxPolicy()
    return SandboxPolicy(
        backend=str(getattr(settings, "sandbox_backend", "auto") or "auto").strip().lower(),
        nsjail_path=str(getattr(settings, "sandbox_nsjail_path", "nsjail") or "nsjail").strip(),
        memory_limit_mb=max(32, int(getattr(settings, "sandbox_memory_limit_mb", 256))),
        max_cpus=max(1, int(getattr(settings, "sandbox_max_cpus", 1))),
        max_processes=max(8, int(getattr(settings, "sandbox_max_processes", 64))),
        max_open_files=max(32, int(getattr(settings, "sandbox_max_open_files", 64))),
        disable_network=bool(getattr(settings, "sandbox_disable_network", True)),
        uid=int(getattr(settings, "sandbox_uid", 65534)),
        gid=int(getattr(settings, "sandbox_gid", 65534)),
        rootless_compat=bool(getattr(settings, "sandbox_rootless_compat", True)),
    )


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
    backend = (policy.backend or "auto").strip().lower()
    if backend not in _VALID_BACKENDS:
        raise SandboxConfigError(f"Unsupported sandbox backend: {policy.backend}")

    if backend == "process":
        return "process"

    nsjail_available = _resolve_nsjail_binary(policy.nsjail_path) is not None
    if backend == "nsjail":
        if not nsjail_available:
            raise SandboxConfigError(f"nsjail not found: {policy.nsjail_path}")
        return "nsjail"

    # auto
    return "nsjail" if nsjail_available else "process"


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

    if backend == "process":
        return python_cmd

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

    cmd.extend(["--", *python_cmd])
    return cmd


def run_python_file(
    script_path: Path,
    args: list[str] | None = None,
    timeout_seconds: float = 8.0,
    settings: Any | None = None,
    cwd: Path | None = None,
    input_text: str | None = None,
) -> SandboxExecResult:
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be > 0")

    script = script_path.resolve()
    if not script.exists():
        raise FileNotFoundError(f"script not found: {script}")

    policy = policy_from_settings(settings)
    backend = resolve_backend(policy)
    working_dir = (cwd or script.parent).resolve()
    command = build_command(
        backend=backend,
        script_path=script,
        args=args or [],
        timeout_seconds=timeout_seconds,
        policy=policy,
        cwd=working_dir,
    )

    started = time.perf_counter()
    try:
        proc = subprocess.run(
            command,
            text=True,
            input=input_text,
            capture_output=True,
            timeout=timeout_seconds,
            check=False,
            cwd=working_dir,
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
        )
