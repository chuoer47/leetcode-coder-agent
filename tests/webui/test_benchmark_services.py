from __future__ import annotations

from pathlib import Path

import leetcode_ma_webui.benchmark_services as benchmark_services
from leetcode_benchmark.model import (
    AgentMetrics,
    BenchmarkSettings,
    ExperimentRunRecord,
    LLMMetrics,
    LocalEvalMetrics,
    OnlineSubmissionMetrics,
)
from mini_codex4lc.model import MiniCodexSettings


def _record(mode: str, *, output_dir: str) -> ExperimentRunRecord:
    return ExperimentRunRecord(
        schema_version="v1",
        experiment_id="bench_demo",
        mode=mode,
        run_id=f"{mode}_r1",
        problem_path="examples/problems/two_sum.json",
        slug="two-sum",
        title="Two Sum",
        source_url="https://leetcode.cn/problems/two-sum/description/",
        difficulty="Easy",
        backend="openai",
        model="qwen3-coder-next:latest",
        output_dir=output_dir,
        wall_clock_ms=1234.5 if mode == "baseline" else 2345.6,
        llm_metrics=LLMMetrics(calls=1, total_tokens=111 if mode == "baseline" else 222),
        local_eval=LocalEvalMetrics(total_tests=4, passed_tests=4, failed_tests=0, pass_ratio=1.0, elapsed_ms=55.0, all_passed=True),
        online_submission=OnlineSubmissionMetrics(
            attempted=True,
            prepared=True,
            submission_id="sub_123" if mode == "baseline" else "sub_456",
            poll_count=2,
            finished=True,
            state="SUCCESS",
            status_msg="Accepted",
            accepted=True,
        ),
        agent_metrics=AgentMetrics(steps_taken=9, tool_calls=6, tool_errors=0) if mode == "agent" else None,
        artifacts={"run_summary_path": f"{output_dir}/run_summary.json"},
    )


def test_run_single_benchmark(monkeypatch, tmp_path: Path) -> None:
    settings = BenchmarkSettings(
        runtime_settings=MiniCodexSettings(),
        reports_dir=tmp_path / "reports",
        outputs_dir=tmp_path / "outputs",
        data_dir=tmp_path / "data",
    )
    problem_path = tmp_path / "two_sum.json"
    problem_path.write_text("{}", encoding="utf-8")

    class _FakeRunner:
        def __init__(self, settings, policy) -> None:
            self.settings = settings
            self.policy = policy

        def run_baseline_single(self, *, problem_path: Path, experiment_id: str):
            assert experiment_id == "bench_demo"
            return _record("baseline", output_dir=str(tmp_path / "outputs" / "baseline"))

        def run_agent_single(self, *, problem_path: Path, experiment_id: str):
            assert self.policy.max_steps == 33
            assert self.policy.enable_duel is False
            return _record("agent", output_dir=str(tmp_path / "outputs" / "agent"))

    def _fake_report(*, experiment_id, baseline_records, agent_records, output_path):
        assert experiment_id == "bench_demo"
        assert baseline_records[0].mode == "baseline"
        assert agent_records[0].mode == "agent"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text("# report\n", encoding="utf-8")

    monkeypatch.setattr(benchmark_services, "load_settings", lambda *args, **kwargs: settings)
    monkeypatch.setattr(benchmark_services, "BenchmarkSuiteRunner", _FakeRunner)
    monkeypatch.setattr(benchmark_services, "write_experiment_report", _fake_report)

    result = benchmark_services.run_single_benchmark(
        {
            "problem_path": str(problem_path),
            "experiment_id": "bench_demo",
            "max_steps": 33,
            "enable_duel": False,
        }
    )

    assert result["experiment_id"] == "bench_demo"
    assert result["comparison"]["slug"] == "two-sum"
    assert result["comparison"]["baseline_online"] == "AC"
    assert result["comparison"]["agent_online"] == "AC"
    assert result["baseline"]["llm_metrics"]["total_tokens"] == 111
    assert result["agent"]["agent_metrics"]["steps_taken"] == 9
    assert result["report_preview"].startswith("# report")


def test_run_single_baseline(monkeypatch, tmp_path: Path) -> None:
    settings = BenchmarkSettings(
        runtime_settings=MiniCodexSettings(),
        reports_dir=tmp_path / "reports",
        outputs_dir=tmp_path / "outputs",
        data_dir=tmp_path / "data",
    )
    problem_path = tmp_path / "two_sum.json"
    problem_path.write_text("{}", encoding="utf-8")

    class _FakeRunner:
        def __init__(self, settings, policy=None) -> None:
            self.settings = settings
            self.policy = policy

        def run_baseline_single(self, *, problem_path: Path, experiment_id: str):
            assert experiment_id == "baseline_demo"
            return _record("baseline", output_dir=str(tmp_path / "outputs" / "baseline"))

    monkeypatch.setattr(benchmark_services, "load_settings", lambda *args, **kwargs: settings)
    monkeypatch.setattr(benchmark_services, "BenchmarkSuiteRunner", _FakeRunner)

    result = benchmark_services.run_single_baseline(
        {
            "problem_path": str(problem_path),
            "experiment_id": "baseline_demo",
        }
    )

    assert result["experiment_id"] == "baseline_demo"
    assert result["baseline"]["slug"] == "two-sum"
    assert result["baseline"]["local_eval"]["passed_tests"] == 4
    assert result["baseline"]["online_submission"]["accepted"] is True
