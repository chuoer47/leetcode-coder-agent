from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class AgentRuntimeSettings:
    timeout_seconds: float = 8.0
    max_test_rounds: int = 2
    generated_test_max_cases: int = 200
    generated_test_seed: int = 42
    generated_test_timeout_seconds: float = 12.0

    @classmethod
    def from_settings(cls, settings: Any) -> "AgentRuntimeSettings":
        return cls(
            timeout_seconds=float(getattr(settings, "timeout_seconds", 8.0)),
            max_test_rounds=int(getattr(settings, "max_test_rounds", 2)),
            generated_test_max_cases=int(getattr(settings, "generated_test_max_cases", 200)),
            generated_test_seed=int(getattr(settings, "generated_test_seed", 42)),
            generated_test_timeout_seconds=float(getattr(settings, "generated_test_timeout_seconds", 12.0)),
        )


@dataclass(frozen=True)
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


def sandbox_policy_from_settings(settings: Any | None = None) -> SandboxPolicy:
    if settings is None:
        return SandboxPolicy()
    if isinstance(settings, SandboxPolicy):
        return settings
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
