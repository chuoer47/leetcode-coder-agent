from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SandboxPolicy:
    backend: str = "auto"
    nsjail_path: str = "nsjail"
    memory_limit_mb: int = 256
    max_cpus: int = 1
    max_processes: int = 64
    max_open_files: int = 64
    disable_network: bool = True
    fail_on_degrade: bool = False
    uid: int = 65534
    gid: int = 65534
    rootless_compat: bool = True
