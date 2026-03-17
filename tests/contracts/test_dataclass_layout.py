from __future__ import annotations

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SRC_ROOT = PROJECT_ROOT / "src"

ALLOWED_PREFIXES = [
    SRC_ROOT / "leetcode_multi_agent" / "model",
    SRC_ROOT / "execution" / "model",
    SRC_ROOT / "leetcode_core" / "model",
]


def test_dataclass_only_under_model_packages() -> None:
    offenders: list[str] = []
    for py_file in SRC_ROOT.rglob("*.py"):
        text = py_file.read_text(encoding="utf-8")
        if "@dataclass" not in text:
            continue
        if not any(str(py_file).startswith(str(prefix)) for prefix in ALLOWED_PREFIXES):
            offenders.append(str(py_file.relative_to(PROJECT_ROOT)))

    assert offenders == []
