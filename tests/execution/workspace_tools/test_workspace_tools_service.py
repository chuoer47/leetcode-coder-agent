from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from execution.model import AgentRuntimeSettings, SandboxPolicy
from execution.service import SandboxExecutionService
from execution.workspace_tools.service import WorkspaceToolService
from leetcode_multi_agent.model import TestCase as LcTestCase


def _service(tmp_path: Path) -> WorkspaceToolService:
    run_root = tmp_path / "run_root"
    run_root.mkdir(parents=True, exist_ok=True)
    exec_service = SandboxExecutionService(
        sandbox_policy=SandboxPolicy(backend="process"),
        agent_settings=AgentRuntimeSettings(),
    )
    return WorkspaceToolService(run_root=run_root, execution_service=exec_service)


def test_workspace_write_and_read_solution_writes_observation(tmp_path: Path) -> None:
    svc = _service(tmp_path)
    result = svc.write_workspace_file(
        filename="solution.py",
        content="def add(a: int, b: int) -> int:\n    return a + b\n",
        arguments={"__audit_step__": 1, "__call_id__": "react-1"},
    )
    assert result["bytes_written"] > 0

    run_root = Path(svc.run_root)
    assert (run_root / "workspace" / "solution.py").exists()
    assert (run_root / "observations" / "step_0001.json").exists()

    read = svc.read_workspace_file(
        filename="solution.py",
        start_line=1,
        end_line=2,
        max_chars=2000,
        arguments={"__audit_step__": 2, "__call_id__": "react-2"},
    )
    assert "def add" in read["content"]
    assert (run_root / "observations" / "step_0002.json").exists()


@pytest.mark.skipif(shutil.which("git") is None, reason="git not installed")
def test_workspace_apply_unified_diff_applies_patch_and_logs(tmp_path: Path) -> None:
    svc = _service(tmp_path)
    _ = svc.write_workspace_file(
        filename="solution.py",
        content="def add(a: int, b: int) -> int:\n    return a + b\n",
        arguments={"__audit_step__": 1, "__call_id__": "react-1"},
    )

    patch_text = (
        "--- solution.py\n"
        "+++ solution.py\n"
        "@@ -1,2 +1,2 @@\n"
        " def add(a: int, b: int) -> int:\n"
        "-    return a + b\n"
        "+    return a - b\n"
    )
    result = svc.apply_unified_diff(
        patch_text=patch_text,
        policy=SandboxPolicy(backend="process"),
        timeout_seconds=5.0,
        arguments={"__audit_step__": 2, "__call_id__": "react-2"},
    )
    assert result["applied"] is True
    assert "solution.py" in result["changed_files"]

    run_root = Path(svc.run_root)
    patched = (run_root / "workspace" / "solution.py").read_text(encoding="utf-8")
    assert "return a - b" in patched

    assert (run_root / "patches" / "step_0002.diff").exists()
    assert (run_root / "observations" / "step_0002.json").exists()


def test_workspace_run_solution_tests_reads_solution_and_logs(tmp_path: Path) -> None:
    svc = _service(tmp_path)
    _ = svc.write_workspace_file(
        filename="solution.py",
        content="def add(a: int, b: int) -> int:\n    return a + b\n",
        arguments={"__audit_step__": 1, "__call_id__": "react-1"},
    )
    result = svc.run_solution_tests(
        function_name="add",
        tests=[LcTestCase(input={"a": 1, "b": 2}, expected=3)],
        timeout_seconds=2.0,
        arguments={"__audit_step__": 2, "__call_id__": "react-2"},
    )
    assert result.all_passed
    assert (Path(svc.run_root) / "observations" / "step_0002.json").exists()


def test_workspace_generate_duel_dataset_and_run_duel(tmp_path: Path) -> None:
    svc = _service(tmp_path)
    _ = svc.write_workspace_file(
        filename="solution.py",
        content="def solve(x: int) -> int:\n    return x * 2\n",
        arguments={"__audit_step__": 1, "__call_id__": "react-1"},
    )
    _ = svc.write_workspace_file(
        filename="oracle.py",
        content="def solve(x: int) -> int:\n    return x + x\n",
        arguments={"__audit_step__": 2, "__call_id__": "react-2"},
    )
    dataset = svc.generate_duel_dataset(
        base_inputs=[{"x": 1}, {"x": 2}],
        extra_inputs=[{"x": 3}],
        max_cases=8,
        max_small_cases=4,
        max_extreme_cases=2,
        seed=7,
        arguments={"__audit_step__": 3, "__call_id__": "react-3"},
    )
    run_root = Path(svc.run_root)
    assert Path(dataset["artifact_path"]).exists()
    assert (run_root / "workspace" / "cases.json").exists()
    assert (run_root / "observations" / "step_0003.json").exists()

    cases = json.loads((run_root / "workspace" / "cases.json").read_text(encoding="utf-8"))
    assert isinstance(cases, list)
    assert len(cases) >= 2

    duel = svc.run_duel(
        function_name="solve",
        timeout_seconds=3.0,
        top_k=2,
        arguments={"__audit_step__": 4, "__call_id__": "react-4"},
    )
    assert duel.all_passed
    assert (run_root / "observations" / "step_0004.json").exists()
