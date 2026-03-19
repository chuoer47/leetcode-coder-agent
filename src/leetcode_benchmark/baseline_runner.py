from __future__ import annotations

import ast
import time
from pathlib import Path

from activity_log import create_event_logger, setup_application_logger
from leetcode_multi_agent.llm import BaseLLMBackend
from mini_codex4lc.backend import build_backend
from tool_executor import ToolExecutionService

from .metrics import llm_metrics_from_log, local_eval_from_payload
from .model import ExperimentRunRecord, OnlineSubmissionMetrics
from .utils import (
    build_run_id,
    difficulty_from_raw,
    ensure_callable_entrypoint,
    load_problem_with_raw,
    normalize_code_text,
    topic_tags_from_raw,
    utc_now_iso,
    write_json,
)


class DirectBaselineRunner:
    def __init__(self, settings, tool_service: ToolExecutionService | None = None):
        self.settings = settings
        self.runtime_settings = settings.runtime_settings
        self.tool_service = tool_service or ToolExecutionService.from_config(settings=self.runtime_settings)
        self.app_logger = setup_application_logger(
            self.runtime_settings,
            log_dir=self.settings.data_dir / "logs",
            logger_namespace="leetcode_benchmark",
        )

    def run_problem(self, problem_path: Path, experiment_id: str) -> ExperimentRunRecord:
        problem, raw_problem = load_problem_with_raw(problem_path)
        run_id = build_run_id("baseline", problem.slug)
        output_dir = self.settings.outputs_dir / "baseline" / problem.slug / run_id
        output_dir.mkdir(parents=True, exist_ok=True)
        log_path = output_dir / "logs" / "run.jsonl"
        event_logger = create_event_logger(
            app_logger=self.app_logger,
            jsonl_path=log_path,
            sqlite_db_path=self.settings.data_dir / "logs" / "events.db",
            base_fields={
                "run_id": run_id,
                "slug": problem.slug,
                "backend": self.runtime_settings.backend,
                "model": self.runtime_settings.model,
                "llm_call_mode": "baseline-direct",
            },
        )

        backend = self._build_backend()
        backend.set_event_logger(event_logger.bind(agent="llm", component="leetcode_benchmark"))

        started_at = utc_now_iso()
        started = time.perf_counter()
        raw_response = ""
        raw_response_path = output_dir / "baseline_raw_response.txt"
        model_payload_path = output_dir / "baseline_payload.json"
        solution_path = output_dir / "solution.py"
        run_summary_path = output_dir / "run_summary.json"
        online_submission_path = output_dir / "online_submission.json"

        error_type = ""
        error_message = ""
        used_placeholder = False
        final_code = ""
        local_eval_payload: dict[str, object] = {
            "total": len(problem.tests),
            "passed_count": 0,
            "failed_count": len(problem.tests),
            "pass_ratio": 0.0,
            "elapsed_ms": 0.0,
            "all_passed": False,
            "runtime_error_type": "",
            "runtime_error": "",
            "results": [],
        }

        try:
            payload = {
                "slug": problem.slug,
                "title": problem.title,
                "signature": problem.signature,
                "constraints": problem.constraints,
                "tests": [item.to_dict() for item in problem.tests],
            }
            write_json(model_payload_path, payload)
            raw_response = backend.chat_text(
                system_prompt=self._system_prompt(),
                user_prompt=self._user_prompt(problem=problem),
                temperature=self.runtime_settings.temperature,
                metadata={"mode": "baseline", "state": "baseline_direct"},
            )
            raw_response_path.write_text(raw_response, encoding="utf-8")
        except Exception as exc:
            error_type = type(exc).__name__
            error_message = str(exc)
            raw_response_path.write_text(raw_response, encoding="utf-8")

        final_code, used_placeholder = self._finalize_code(
            raw_response=raw_response,
            function_name=problem.function_name,
        )
        solution_path.write_text(final_code, encoding="utf-8")

        try:
            run_result = self.tool_service.run_solution(
                code=final_code,
                function_name=problem.function_name,
                tests=problem.tests,
                timeout_seconds=float(self.runtime_settings.timeout_seconds),
            )
            local_eval_payload = run_result.to_dict()
        except Exception as exc:
            error_type = error_type or type(exc).__name__
            error_message = error_message or str(exc)
            local_eval_payload = {
                "total": len(problem.tests),
                "passed_count": 0,
                "failed_count": len(problem.tests),
                "pass_ratio": 0.0,
                "elapsed_ms": 0.0,
                "all_passed": False,
                "runtime_error_type": type(exc).__name__,
                "runtime_error": str(exc),
                "results": [],
            }

        llm_metrics = llm_metrics_from_log(log_path)
        local_eval = local_eval_from_payload(local_eval_payload)
        finished_at = utc_now_iso()
        wall_clock_ms = (time.perf_counter() - started) * 1000

        summary_payload = {
            "schema_version": "v1",
            "runner": "baseline_direct",
            "summary": {
                "run_id": run_id,
                "mode": "baseline",
                "backend": self.runtime_settings.backend,
                "model": self.runtime_settings.model,
                "output_dir": str(output_dir),
                "final_passed": local_eval.all_passed,
                "final_pass_count": local_eval.passed_tests,
                "total_tests": local_eval.total_tests,
            },
            "problem": problem.to_prompt_payload(),
            "final_run": local_eval_payload,
            "baseline": {
                "used_placeholder": used_placeholder,
                "raw_response_chars": len(raw_response),
                "llm_metrics": llm_metrics.to_dict(),
            },
        }
        write_json(run_summary_path, summary_payload)

        return ExperimentRunRecord(
            schema_version="v1",
            experiment_id=experiment_id,
            mode="baseline",
            run_id=run_id,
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
            baseline_notes={
                "used_placeholder": used_placeholder,
                "raw_response_chars": len(raw_response),
            },
            artifacts={
                "raw_response_path": str(raw_response_path),
                "run_summary_path": str(run_summary_path),
                "log_path": str(log_path),
                "online_submission_path": str(online_submission_path),
            },
            error_type=error_type,
            error_message=error_message,
        )

    def _build_backend(self) -> BaseLLMBackend:
        return build_backend(self.runtime_settings)

    @staticmethod
    def _system_prompt() -> str:
        return "\n".join(
            [
                "你是一个直接解 LeetCode 的 Python 选手。",
                "这是 one-shot baseline，不允许自我反思、多轮修复、工具调用或额外解释。",
                "只输出可执行 Python 代码，不要输出 Markdown 代码块，不要输出自然语言解释。",
                "必须实现题目要求的顶层函数，函数名必须严格匹配 signature。",
                "可以定义辅助函数、辅助类、导入标准库。",
                "不要包装成 class Solution，除非你确实同时保留了顶层函数。",
            ]
        )

    @staticmethod
    def _user_prompt(*, problem) -> str:
        test_lines = []
        for index, case in enumerate(problem.tests[:3], start=1):
            test_lines.append(f"样例{index}: input={case.input} expected={case.expected}")
        return "\n\n".join(
            [
                f"题目: {problem.title} ({problem.slug})",
                f"函数签名:\n{problem.signature}",
                "题目描述:\n" + problem.description,
                "约束:\n" + ("\n".join(problem.constraints) if problem.constraints else "无"),
                "题面样例:\n" + ("\n".join(test_lines) if test_lines else "无"),
                "请直接输出完整 Python 代码。",
            ]
        )

    def _finalize_code(self, *, raw_response: str, function_name: str) -> tuple[str, bool]:
        normalized = normalize_code_text(raw_response)
        used_placeholder = False
        if not normalized:
            return self._placeholder_code(function_name), True

        normalized = ensure_callable_entrypoint(normalized, function_name)
        if self._has_runnable_entrypoint(normalized, function_name):
            return normalized, False

        placeholder = self._placeholder_code(function_name)
        merged = normalized.rstrip() + "\n\n" + placeholder
        used_placeholder = True
        return merged, used_placeholder

    @staticmethod
    def _has_runnable_entrypoint(code: str, function_name: str) -> bool:
        try:
            module = ast.parse(code)
        except Exception:
            return False
        for node in module.body:
            if isinstance(node, ast.FunctionDef) and node.name == function_name:
                return True
            if isinstance(node, ast.ClassDef) and node.name == "Solution":
                for child in node.body:
                    if isinstance(child, ast.FunctionDef) and child.name == function_name:
                        return True
        return False

    @staticmethod
    def _placeholder_code(function_name: str) -> str:
        name = str(function_name or "solve").strip() or "solve"
        return (
            f"def {name}(*args, **kwargs):\n"
            "    raise NotImplementedError('baseline 未产出有效可提交代码')\n"
        )
