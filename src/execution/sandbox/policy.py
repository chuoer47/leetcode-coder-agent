from __future__ import annotations

from typing import Any

from ..model import SandboxPolicy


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
        fail_on_degrade=bool(getattr(settings, "sandbox_fail_on_degrade", False)),
        uid=int(getattr(settings, "sandbox_uid", 65534)),
        gid=int(getattr(settings, "sandbox_gid", 65534)),
        rootless_compat=bool(getattr(settings, "sandbox_rootless_compat", True)),
    )
