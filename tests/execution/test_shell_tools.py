from __future__ import annotations

from pathlib import Path

import pytest

from execution import ShellToolService
from execution.model import SandboxPolicy


def _service(tmp_path: Path) -> ShellToolService:
    workspace = tmp_path / "workspace"
    workspace.mkdir(parents=True, exist_ok=True)
    return ShellToolService(
        sandbox_policy=SandboxPolicy(backend="process"),
        workspace_root=workspace,
        default_timeout_seconds=2.0,
    )


def test_shell_list_and_read_file(tmp_path: Path) -> None:
    service = _service(tmp_path)
    workspace = service.workspace_root
    sample = workspace / "demo.txt"
    sample.write_text("line1\nline2\nline3\n", encoding="utf-8")

    listed = service.list_directory({"path": ".", "recursive": False})
    assert listed["entries_count"] > 0
    assert "sandbox_degraded" in listed
    assert "degrade_reason" in listed

    read = service.read_file(
        {
            "path": "demo.txt",
            "start_line": 2,
            "end_line": 3,
        }
    )
    assert read["content"].strip() == "line2\nline3"
    assert "sandbox_degraded" in read
    assert "degrade_reason" in read

    searched = service.search_text(
        {
            "path": ".",
            "query": "line2",
            "glob": "*.txt",
        }
    )
    assert searched["match_count"] == 1
    assert searched["matches"][0]["path"] == "demo.txt"
    assert "sandbox_degraded" in searched
    assert "degrade_reason" in searched


def test_shell_write_file_requires_mutation_permission(tmp_path: Path) -> None:
    service = _service(tmp_path)

    with pytest.raises(PermissionError):
        service.write_file(
            {
                "path": "out.txt",
                "content": "abc",
            },
            allow_mutation=False,
        )


def test_shell_write_file_success(tmp_path: Path) -> None:
    service = _service(tmp_path)

    write = service.write_file(
        {
            "path": "dir/out.txt",
            "content": "hello",
            "create_parents": True,
        },
        allow_mutation=True,
    )
    assert write["bytes_written"] == len("hello".encode("utf-8"))
    assert "sandbox_degraded" in write
    assert "degrade_reason" in write

    target = service.workspace_root / "dir" / "out.txt"
    assert target.read_text(encoding="utf-8") == "hello"


def test_shell_environment_info(tmp_path: Path) -> None:
    service = _service(tmp_path)
    info = service.environment_info({"env_keys": ["HOME"]})

    assert "python_version" in info["outputs"]
    assert "HOME" in info["env"]
