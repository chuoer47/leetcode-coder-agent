from __future__ import annotations

from pathlib import Path

from leetcode_benchmark.metrics import agent_metrics_from_output
from leetcode_benchmark.utils import write_json


def test_agent_metrics_from_output_aggregates_tool_stats(tmp_path: Path) -> None:
    output_dir = tmp_path / "agent-run"
    output_dir.mkdir(parents=True, exist_ok=True)

    write_json(
        output_dir / "run_summary.json",
        {
            "summary": {
                "steps_taken": 6,
                "tool_calls": 5,
                "tool_errors": 1,
                "stopped_reason": "final_answer",
            },
            "working_state": {
                "duel_cases_count": 12,
                "duel_run": {"mismatch_total": 1},
            },
            "retrieved_memories": [{"id": 1}, {"id": 2}],
        },
    )
    write_json(
        output_dir / "react_trace.json",
        [
            {"action_type": "tool_call", "tool_name": "template_retrieve", "status": "ok"},
            {"action_type": "tool_call", "tool_name": "workspace_write_solution", "status": "ok"},
            {"action_type": "tool_call", "tool_name": "workspace_write_solution", "status": "error"},
            {"action_type": "tool_call", "tool_name": "workspace_run_solution_tests", "status": "ok"},
            {"action_type": "final_answer", "tool_name": "", "status": "ok"},
        ],
    )

    metrics = agent_metrics_from_output(output_dir)

    assert metrics.steps_taken == 6
    assert metrics.tool_calls == 5
    assert metrics.tool_errors == 1
    assert metrics.duel_cases_count == 12
    assert metrics.duel_mismatch_total == 1
    assert metrics.memory_hits == 2
    assert metrics.tool_stats == {
        "template_retrieve": {"calls": 1, "ok": 1, "error": 0},
        "workspace_write_solution": {"calls": 2, "ok": 1, "error": 1},
        "workspace_run_solution_tests": {"calls": 1, "ok": 1, "error": 0},
    }
