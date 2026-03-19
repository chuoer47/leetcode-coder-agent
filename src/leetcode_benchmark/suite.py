from __future__ import annotations

import time
from dataclasses import replace
from pathlib import Path
from typing import Iterable

from mini_codex4lc.model import SingleAgentPolicy
from mini_codex4lc.runner import MiniCodexRunner
from tool_executor import ToolExecutionService

from .baseline_runner import DirectBaselineRunner
from .metrics import agent_metrics_from_output, build_summary, llm_metrics_from_log, local_eval_from_payload
from .model import ExperimentRunRecord, OnlineSubmissionMetrics
from .report import load_record_file, write_experiment_report
from .submission import SubmissionScheduler, prepare_submit_and_poll
from .utils import build_run_id, difficulty_from_raw, load_problem_with_raw, read_json, topic_tags_from_raw, utc_now_iso, write_json


class BenchmarkSuiteRunner:
    def __init__(self, settings, policy: SingleAgentPolicy | None = None):
        self.settings = settings
        self.runtime_settings = settings.runtime_settings
        self.policy = policy or SingleAgentPolicy.from_settings(self.runtime_settings)
        self.tool_service = ToolExecutionService.from_config(settings=self.runtime_settings)
        self.baseline_runner = DirectBaselineRunner(settings=settings, tool_service=self.tool_service)
        self.scheduler = SubmissionScheduler(
            delay_seconds=self.settings.submit_delay_seconds,
            jitter_seconds=self.settings.submit_jitter_seconds,
        )

    def run_probe(self, problem_path: Path, *, mode: str = "baseline", experiment_id: str | None = None) -> ExperimentRunRecord:
        resolved_id = experiment_id or build_run_id("probe", problem_path.stem)
        probe_dir = self._experiment_dir(resolved_id) / "probe"
        probe_dir.mkdir(parents=True, exist_ok=True)
        if mode == "agent":
            record = self.run_agent_single(problem_path=problem_path, experiment_id=resolved_id)
        else:
            record = self.run_baseline_single(problem_path=problem_path, experiment_id=resolved_id)
        write_json(probe_dir / f"{mode}.json", record.to_dict())
        return record

    def run_baseline_single(self, *, problem_path: Path, experiment_id: str) -> ExperimentRunRecord:
        record_path = self._record_path(experiment_id, "baseline", problem_path.stem)
        existing = self._load_existing(record_path)
        if existing is not None:
            return existing

        record = self.baseline_runner.run_problem(problem_path=problem_path, experiment_id=experiment_id)
        online_metrics = prepare_submit_and_poll(
            tool_service=self.tool_service,
            output_dir=Path(record.output_dir),
            url_or_slug=record.slug,
            timeout_seconds=float(self.runtime_settings.leetcode_submit_timeout_seconds),
            poll_interval_seconds=float(self.settings.submit_poll_interval_seconds),
            max_polls=int(self.settings.submit_max_polls),
            scheduler=self.scheduler,
            artifact_path=Path(record.artifacts.get("online_submission_path", Path(record.output_dir) / "online_submission.json")),
        )
        final_record = replace(record, online_submission=online_metrics)
        self._write_record(record_path, final_record)
        return final_record

    def run_agent_single(self, *, problem_path: Path, experiment_id: str) -> ExperimentRunRecord:
        record_path = self._record_path(experiment_id, "agent", problem_path.stem)
        existing = self._load_existing(record_path)
        if existing is not None:
            return existing

        problem, raw_problem = load_problem_with_raw(problem_path)
        started_at = utc_now_iso()
        started = time.perf_counter()
        error_type = ""
        error_message = ""

        try:
            runner = MiniCodexRunner(settings=self.runtime_settings, policy=self.policy)
            summary = runner.run_problem(problem_path)
            output_dir = Path(summary.output_dir)
        except Exception as exc:
            error_type = type(exc).__name__
            error_message = str(exc)
            run_id = build_run_id("agent-fallback", problem.slug)
            output_dir = self._build_agent_fallback_output(problem=problem, run_id=run_id, error_type=error_type, error_message=error_message)
            summary = None

        run_summary = read_json(output_dir / "run_summary.json")
        llm_metrics = llm_metrics_from_log(output_dir / "logs" / "run.jsonl")
        final_run = run_summary.get("final_run") if isinstance(run_summary.get("final_run"), dict) else {}
        local_eval = local_eval_from_payload(final_run)
        agent_metrics = agent_metrics_from_output(output_dir)
        finished_at = utc_now_iso()
        wall_clock_ms = (time.perf_counter() - started) * 1000

        record = ExperimentRunRecord(
            schema_version="v1",
            experiment_id=experiment_id,
            mode="agent",
            run_id=str(run_summary.get("summary", {}).get("run_id", "") or (summary.run_id if summary is not None else output_dir.name)),
            problem_path=str(problem_path),
            slug=problem.slug,
            title=problem.title,
            source_url=str(raw_problem.get("source_url", "") or ""),
            difficulty=difficulty_from_raw(raw_problem),
            topic_tags=topic_tags_from_raw(raw_problem),
            backend=self.runtime_settings.backend,
            model=self.runtime_settings.model,
            output_dir=str(output_dir),
            started_at=started_at,
            finished_at=finished_at,
            wall_clock_ms=wall_clock_ms,
            llm_metrics=llm_metrics,
            local_eval=local_eval,
            online_submission=OnlineSubmissionMetrics(),
            agent_metrics=agent_metrics,
            baseline_notes={},
            artifacts={
                "run_summary_path": str(output_dir / "run_summary.json"),
                "log_path": str(output_dir / "logs" / "run.jsonl"),
                "online_submission_path": str(output_dir / "online_submission.json"),
            },
            error_type=error_type,
            error_message=error_message,
        )

        online_metrics = prepare_submit_and_poll(
            tool_service=self.tool_service,
            output_dir=output_dir,
            url_or_slug=problem.slug,
            timeout_seconds=float(self.runtime_settings.leetcode_submit_timeout_seconds),
            poll_interval_seconds=float(self.settings.submit_poll_interval_seconds),
            max_polls=int(self.settings.submit_max_polls),
            scheduler=self.scheduler,
            artifact_path=output_dir / "online_submission.json",
        )
        final_record = replace(record, online_submission=online_metrics)
        self._write_record(record_path, final_record)
        return final_record

    def run_baseline_batch(self, *, problems_dir: Path, experiment_id: str | None = None) -> list[ExperimentRunRecord]:
        resolved_id = experiment_id or build_run_id("baseline-batch", problems_dir.name)
        records = [self.run_baseline_single(problem_path=path, experiment_id=resolved_id) for path in self._problem_files(problems_dir)]
        self._write_summary(resolved_id, "baseline", records)
        return records

    def run_agent_batch(self, *, problems_dir: Path, experiment_id: str | None = None) -> list[ExperimentRunRecord]:
        resolved_id = experiment_id or build_run_id("agent-batch", problems_dir.name)
        records = [self.run_agent_single(problem_path=path, experiment_id=resolved_id) for path in self._problem_files(problems_dir)]
        self._write_summary(resolved_id, "agent", records)
        return records

    def run_suite(self, *, problems_dir: Path, probe_problem: Path | None = None, experiment_id: str | None = None) -> Path:
        resolved_id = experiment_id or build_run_id("suite", problems_dir.name)
        if probe_problem is not None:
            self.run_probe(problem_path=probe_problem, mode="baseline", experiment_id=resolved_id)
        baseline_records = self.run_baseline_batch(problems_dir=problems_dir, experiment_id=resolved_id)
        agent_records = self.run_agent_batch(problems_dir=problems_dir, experiment_id=resolved_id)
        report_path = self._experiment_dir(resolved_id) / "comparison_report.md"
        write_experiment_report(
            experiment_id=resolved_id,
            baseline_records=baseline_records,
            agent_records=agent_records,
            output_path=report_path,
        )
        return report_path

    def _build_agent_fallback_output(self, *, problem, run_id: str, error_type: str, error_message: str) -> Path:
        output_dir = self.settings.outputs_dir / "agent_fallback" / problem.slug / run_id
        output_dir.mkdir(parents=True, exist_ok=True)
        placeholder_code = (
            f"def {problem.function_name}(*args, **kwargs):\n"
            "    raise NotImplementedError('agent 运行失败，使用回退占位实现')\n"
        )
        write_json(
            output_dir / "run_summary.json",
            {
                "schema_version": "v2",
                "runner": "mini_codex4lc_fallback",
                "summary": {
                    "run_id": run_id,
                    "slug": problem.slug,
                    "title": problem.title,
                    "backend": self.runtime_settings.backend,
                    "model": self.runtime_settings.model,
                    "output_dir": str(output_dir),
                    "final_passed": False,
                    "final_pass_count": 0,
                    "total_tests": len(problem.tests),
                    "steps_taken": 0,
                    "tool_calls": 0,
                    "tool_errors": 1,
                    "stopped_reason": "runner_exception_fallback",
                },
                "problem": problem.to_prompt_payload(),
                "working_state": {},
                "retrieved_memories": [],
                "final_run": {
                    "runtime_error": error_message,
                    "runtime_error_type": error_type,
                    "elapsed_ms": 0.0,
                    "total": len(problem.tests),
                    "passed_count": 0,
                    "failed_count": len(problem.tests),
                    "pass_ratio": 0.0,
                    "all_passed": False,
                    "results": [],
                },
            },
        )
        write_json(
            output_dir / "state_machine.json",
            {
                "schema_version": "v2",
                "sequence": [],
                "state_defaults": {},
                "history": [],
                "base_repairs_used": 0,
                "duel_repairs_used": 0,
            },
        )
        write_json(output_dir / "react_trace.json", [])
        (output_dir / "logs").mkdir(parents=True, exist_ok=True)
        (output_dir / "logs" / "run.jsonl").write_text("", encoding="utf-8")
        (output_dir / "solution.py").write_text(placeholder_code, encoding="utf-8")
        return output_dir

    def _write_record(self, record_path: Path, record: ExperimentRunRecord) -> None:
        write_json(record_path, record.to_dict())

    def _load_existing(self, record_path: Path) -> ExperimentRunRecord | None:
        if not self.settings.skip_existing:
            return None
        if not record_path.exists() or not record_path.is_file():
            return None
        return load_record_file(record_path)

    def _write_summary(self, experiment_id: str, mode: str, records: list[ExperimentRunRecord]) -> None:
        summary = build_summary(experiment_id, mode, records)
        summary_path = self._experiment_dir(experiment_id) / f"{mode}_summary.json"
        write_json(summary_path, summary.to_dict())

    def _record_path(self, experiment_id: str, mode: str, slug: str) -> Path:
        return self._experiment_dir(experiment_id) / "records" / mode / f"{slug}.json"

    def _experiment_dir(self, experiment_id: str) -> Path:
        return self.settings.reports_dir / experiment_id

    @staticmethod
    def _problem_files(problems_dir: Path) -> list[Path]:
        files = sorted(path for path in problems_dir.glob("*.json") if path.is_file())
        if not files:
            raise FileNotFoundError(f"未在目录中找到题目 JSON: {problems_dir}")
        return files
