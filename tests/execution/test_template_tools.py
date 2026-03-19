from __future__ import annotations

from pathlib import Path

from execution.model import SandboxPolicy
from execution.template_tools import TemplateToolService


def _service(template_root: Path) -> TemplateToolService:
    return TemplateToolService(
        sandbox_policy=SandboxPolicy(backend="process"),
        template_root=template_root,
        default_timeout_seconds=2.0,
    )


def test_template_tools_list_read_search(tmp_path: Path) -> None:
    template_root = tmp_path / "templates"
    category = template_root / "strings"
    category.mkdir(parents=True, exist_ok=True)
    (template_root / "README.md").write_text("# index\n", encoding="utf-8")
    (category / "kmp_prefix_function.py").write_text(
        '"""KMP 模板"""\n\ndef prefix_function(pattern: str) -> list[int]:\n    return [0] * len(pattern)\n',
        encoding="utf-8",
    )

    service = _service(template_root)

    listed = service.list_directory({"path": ".", "recursive": True, "include_hidden": False})
    read = service.read_file({"path": "strings/kmp_prefix_function.py", "start_line": 1, "end_line": 3})
    searched = service.search_text({"query": "prefix_function", "path": ".", "glob": "*.py", "max_matches": 5})

    assert listed["entries_count"] >= 2
    assert "KMP 模板" in read["content"]
    assert searched["match_count"] >= 1
    assert searched["matches"][0]["path"] == "strings/kmp_prefix_function.py"


def test_template_tools_reject_path_escape(tmp_path: Path) -> None:
    template_root = tmp_path / "templates"
    template_root.mkdir(parents=True, exist_ok=True)
    outside = tmp_path / "outside.txt"
    outside.write_text("secret", encoding="utf-8")

    service = _service(template_root)

    try:
        service.read_file({"path": "../outside.txt"})
    except PermissionError:
        return
    raise AssertionError("expected PermissionError")
