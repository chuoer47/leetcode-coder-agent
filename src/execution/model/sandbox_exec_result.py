from __future__ import annotations

from dataclasses import dataclass


@dataclass
class SandboxExecResult:
    backend: str
    command: list[str]
    returncode: int
    stdout: str
    stderr: str
    elapsed_ms: float
    timed_out: bool = False
    sandbox_degraded: bool = False
    degrade_reason: str = ""
