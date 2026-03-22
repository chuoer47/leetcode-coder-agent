from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .layout import RunWorkspace


def _step_stem(step: int) -> str:
    idx = int(step)
    if idx <= 0:
        idx = 1
    return f"step_{idx:04d}"


def utc_now_iso() -> str:
    return datetime.now(tz=timezone.utc).isoformat()


def write_patch(*, workspace: RunWorkspace, step: int, patch_text: str) -> Path:
    workspace.ensure_layout()
    target = workspace.patches_dir / f"{_step_stem(step)}.diff"
    target.write_text(str(patch_text or ""), encoding="utf-8")
    try:
        target.chmod(0o644)
    except Exception:
        pass
    return target


def write_observation(*, workspace: RunWorkspace, step: int, payload: dict[str, Any]) -> Path:
    workspace.ensure_layout()
    target = workspace.observations_dir / f"{_step_stem(step)}.json"
    body = dict(payload)
    body.setdefault("schema_version", "v2")
    body.setdefault("timestamp_utc", utc_now_iso())
    body.setdefault("step", int(step))
    target.write_text(json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        target.chmod(0o644)
    except Exception:
        pass
    return target

