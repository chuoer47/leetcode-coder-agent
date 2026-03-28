from __future__ import annotations

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SRC_ROOT = PROJECT_ROOT / "src"

ALLOWED_PREFIXES = [
    SRC_ROOT / "multi_agent" / "model",
    SRC_ROOT / "react_agent" / "model",
    SRC_ROOT / "benchmark" / "model",
    SRC_ROOT / "execution" / "model",
    SRC_ROOT / "core" / "model",
    SRC_ROOT / "tool_executor" / "model",
]

ALLOWED_FILES = {
    SRC_ROOT / "tool_executor" / "registry.py",
    SRC_ROOT / "tool_executor" / "template_scout.py",
    SRC_ROOT / "execution" / "workspace_tools" / "layout.py",
    SRC_ROOT / "execution" / "workspace_tools" / "service.py",
    SRC_ROOT / "react_agent" / "risk_tracker.py",
}


def test_dataclass_only_under_model_packages() -> None:
    offenders: list[str] = []
    for py_file in SRC_ROOT.rglob("*.py"):
        text = py_file.read_text(encoding="utf-8")
        if "@dataclass" not in text:
            continue
        if py_file in ALLOWED_FILES:
            continue
        if not any(str(py_file).startswith(str(prefix)) for prefix in ALLOWED_PREFIXES):
            offenders.append(str(py_file.relative_to(PROJECT_ROOT)))

    assert offenders == []
