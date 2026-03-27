from __future__ import annotations

from pathlib import Path

from leetcode_benchmark.model import AgentMetrics, ExperimentRunRecord, LLMMetrics, LocalEvalMetrics, OnlineSubmissionMetrics
from leetcode_benchmark.report import load_record_file, write_experiment_report
from leetcode_benchmark.utils import write_json


def _record(mode: str, slug: str, accepted: bool) -> ExperimentRunRecord:
    return ExperimentRunRecord(
        schema_version="v1",
        experiment_id="exp_1",
        mode=mode,
        run_id=f"{mode}_{slug}",
        problem_path=f"data/test/{slug}.json",
        slug=slug,
        title=slug,
        source_url="",
        difficulty="Medium",
        topic_tags=["array"],
        backend="openai",
        model="qwen",
        output_dir=f"outputs/{mode}/{slug}",
        started_at="2026-03-19T00:00:00+00:00",
        finished_at="2026-03-19T00:00:01+00:00",
        wall_clock_ms=1000.0,
        llm_metrics=LLMMetrics(calls=1, total_duration_ms=800.0, total_tokens=120),
        local_eval=LocalEvalMetrics(total_tests=3, passed_tests=3 if accepted else 1, failed_tests=0 if accepted else 2, pass_ratio=1.0 if accepted else 0.3333, all_passed=accepted),
        online_submission=OnlineSubmissionMetrics(attempted=True, prepared=True, finished=True, accepted=accepted, status_msg="Accepted" if accepted else "Wrong Answer"),
        agent_metrics=(
            AgentMetrics(
                steps_taken=4,
                tool_calls=2,
                tool_stats={
                    "workspace_write_solution": {"calls": 1, "ok": 1, "error": 0},
                    "workspace_run_solution_tests": {"calls": 1, "ok": 1, "error": 0},
                },
            )
            if mode == "agent"
            else None
        ),
    )


def test_load_record_file_roundtrip(tmp_path: Path) -> None:
    record = _record("agent", "two-sum", True)
    path = tmp_path / "record.json"
    write_json(path, record.to_dict())

    loaded = load_record_file(path)

    assert loaded.slug == "two-sum"
    assert loaded.online_submission.accepted is True
    assert loaded.llm_metrics.total_tokens == 120
    assert loaded.agent_metrics is not None
    assert loaded.agent_metrics.tool_stats == {
        "workspace_write_solution": {"calls": 1, "ok": 1, "error": 0},
        "workspace_run_solution_tests": {"calls": 1, "ok": 1, "error": 0},
    }


def test_write_experiment_report(tmp_path: Path) -> None:
    report_path = tmp_path / "comparison_report.md"
    write_experiment_report(
        experiment_id="exp_1",
        baseline_records=[_record("baseline", "a", False), _record("baseline", "b", True)],
        agent_records=[_record("agent", "a", True), _record("agent", "b", True)],
        output_path=report_path,
    )

    text = report_path.read_text(encoding="utf-8")
    assert "仅 Agent AC：1" in text
    assert "仅 Baseline AC：0" in text
    assert "a" in text
    assert report_path.with_suffix(".baseline.summary.json").exists()
    assert report_path.with_suffix(".agent.summary.json").exists()
