from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any

from activity_log import EventLogger, NOOP_EVENT_LOGGER, create_run_event_logger, setup_application_logger
from execution import (
    AgentRuntimeSettings,
    ExecutionService,
)
from tool_executor import ToolExecutionService
from .agents import NoteWriterAgent, ReviewerAgent, ScoreAgent, SolverAgent, TestAgent
from .config import Settings
from .llm.backend import BaseLLMBackend, OpenAICompatibleBackend
from .errors import LLMError
from .model import (
    CandidateResult,
    GeneratedTestBundle,
    NoteResult,
    Problem,
    ProblemRunSummary,
    RetrievedMemory,
    ReviewResult,
    RunResult,
    RunRecord,
    ScoreAgentContext,
    ScoreAgentResult,
    SolutionDraft,
    TestGenerationRequest,
    TestRoundResult,
)
from .scoring.scorer import (
    build_rule_scorecard_and_vote,
    choose_winner,
    fuse_scorecard,
    scorecard_to_vote,
)
from .io.storage import SQLiteStorage


class MultiAgentOrchestrator:
    def __init__(
        self,
        settings: Settings,
        backend: BaseLLMBackend | None = None,
        execution_service: ExecutionService | None = None,
    ):
        self.settings = settings
        self.agent_settings = AgentRuntimeSettings.from_settings(settings)
        self.backend = backend or self._build_backend(settings)
        self.storage = SQLiteStorage(settings.db_path)
        self.tool_service = ToolExecutionService.from_config(settings=settings)
        self.app_logger = setup_application_logger(settings, logger_namespace="multi_agent")
        self._run_logger: EventLogger = NOOP_EVENT_LOGGER
        self.execution_service = execution_service or self.tool_service

        self.solver = SolverAgent(self.backend, temperature=settings.temperature)
        self.reviewer = ReviewerAgent(self.backend, temperature=settings.temperature)
        self.test_agent = TestAgent(
            self.backend,
            execution_service=self.execution_service,
            temperature=settings.temperature,
        )
        self.score_agent = ScoreAgent(self.backend, temperature=settings.temperature)
        self.note_writer = NoteWriterAgent(self.backend, temperature=settings.temperature)

    def _build_backend(self, settings: Settings):
        if settings.backend != "openai":
            raise LLMError(f"Unsupported backend: {settings.backend}. Only 'openai' compatible API is supported.")
        return OpenAICompatibleBackend(
            api_key=settings.api_key,
            base_url=settings.base_url,
            model=settings.model,
            timeout_seconds=settings.api_timeout_seconds,
            max_retries=settings.api_max_retries,
            prompt_log_mode=settings.log_prompt_mode,
            code_log_mode=settings.log_code_mode,
            log_preview_chars=settings.log_preview_chars,
        )

    def _query_memories(self, problem: Problem) -> list[RetrievedMemory]:
        if not self.settings.enable_rag:
            return []

        query_text = "\n".join(
            [
                problem.slug,
                problem.title,
                problem.description,
                "\n".join(problem.constraints),
            ]
        )
        return self.tool_service.retrieve_memories(
            query_text=query_text,
            top_k=max(1, self.settings.rag_top_k),
        )

    @staticmethod
    def _dedup_profiles(profiles: list[str] | tuple[str, ...]) -> list[str]:
        result: list[str] = []
        seen: set[str] = set()
        for item in profiles:
            profile = item.strip().lower()
            if not profile or profile in seen:
                continue
            seen.add(profile)
            result.append(profile)
        if not result:
            return ["baseline"]
        return result

    def _default_test_request(self) -> TestGenerationRequest:
        return TestGenerationRequest(
            should_generate=True,
            reason="默认扩展测试策略",
            priority="medium",
            focus_categories=["edge", "large", "random", "adversarial"],
            max_cases=self.agent_settings.generated_test_max_cases,
            seed=self.agent_settings.generated_test_seed,
            max_generation_seconds=self.agent_settings.generated_test_timeout_seconds,
        )

    @staticmethod
    def _combine_score(base_run, test_rounds: list[TestRoundResult]) -> tuple[float, float]:
        base_ratio = base_run.pass_ratio
        if not test_rounds:
            return base_ratio, base_ratio
        ext_ratios = [item.run_result.pass_ratio for item in test_rounds]
        ext_avg = sum(ext_ratios) / len(ext_ratios)
        return base_ratio, ext_avg

    @staticmethod
    def _extract_max_elapsed_ms(test_rounds: list[TestRoundResult]) -> float:
        if not test_rounds:
            return 0.0
        return max((item.run_result.elapsed_ms for item in test_rounds), default=0.0)

    @staticmethod
    def _summarize_value(value: Any, preview_chars: int = 180) -> str:
        try:
            text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        except Exception:
            text = repr(value)
        byte_size = len(text.encode("utf-8"))
        preview = text[:preview_chars]
        if len(text) > preview_chars:
            preview += "...(truncated)"
        return f"bytes={byte_size}; preview={preview}"

    @classmethod
    def _summarize_failed_case(cls, case) -> dict[str, Any]:
        error_text = str(case.error or "").strip()
        error_type = "WrongAnswer"
        message = (
            f"expected={cls._summarize_value(case.expected)}; actual={cls._summarize_value(case.actual)}"
        )
        if error_text:
            parsed = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_\.]*)\s*:\s*(.+)$", error_text, re.S)
            if parsed:
                error_type = parsed.group(1).strip()
                message = parsed.group(2).strip()
            else:
                error_type = "RuntimeError"
                message = error_text
        if len(message) > 360:
            message = message[:360] + "...(truncated)"
        return {
            "index": case.index,
            "error_type": error_type,
            "message": message,
            "input_summary": cls._summarize_value(case.input),
            "expected_summary": cls._summarize_value(case.expected),
            "actual_summary": cls._summarize_value(case.actual),
        }

    @classmethod
    def _summarize_run_for_llm(cls, run_result, failed_top_k: int = 3) -> dict[str, Any]:
        failed_cases = [item for item in run_result.results if not item.passed]
        return {
            "total": run_result.total,
            "passed_count": run_result.passed_count,
            "failed_count": run_result.failed_count,
            "pass_ratio": round(run_result.pass_ratio, 4),
            "elapsed_ms": round(run_result.elapsed_ms, 2),
            "runtime_error_type": run_result.runtime_error_type,
            "runtime_error": run_result.runtime_error,
            "failed_samples_total": len(failed_cases),
            "failed_samples_included": min(len(failed_cases), max(1, failed_top_k)),
            "failed_samples": [
                cls._summarize_failed_case(item)
                for item in failed_cases[: max(1, failed_top_k)]
            ],
        }

    @classmethod
    def _summarize_test_rounds_for_score(cls, test_rounds: list[TestRoundResult]) -> list[dict[str, Any]]:
        payload: list[dict[str, Any]] = []
        for item in test_rounds:
            payload.append(
                {
                    "round_index": item.round_index,
                    "request": item.request.to_dict(),
                    "generated_tests_count": len(item.bundle.tests),
                    "generated_tests_dataset_path": item.bundle.dataset_path,
                    "run_result": cls._summarize_run_for_llm(item.run_result, failed_top_k=3),
                    "review_after": item.review_after.to_dict(),
                }
            )
        return payload

    def _log(self, event_name: str, level: str = "INFO", **fields) -> None:
        self._run_logger.event(event_name, level=level, **fields)

    def _build_score_payload(
        self,
        problem: Problem,
        draft: SolutionDraft,
        review: ReviewResult,
        final_run,
        test_rounds: list[TestRoundResult],
        rule_scorecard,
    ) -> ScoreAgentContext:
        base_ratio, ext_ratio = self._combine_score(final_run, test_rounds)
        return ScoreAgentContext(
            schema_version="v1",
            problem=problem.to_prompt_payload(),
            time_complexity=draft.time_complexity,
            space_complexity=draft.space_complexity,
            base_pass_ratio=base_ratio,
            ext_pass_ratio=ext_ratio,
            risk_score=review.risk_score,
            risk_level=review.risk_level,
            readability_hint=rule_scorecard.readability,
            base_elapsed_ms=final_run.elapsed_ms,
            ext_elapsed_ms_max=self._extract_max_elapsed_ms(test_rounds),
            test_rounds=self._summarize_test_rounds_for_score(test_rounds),
        )

    def _score_candidate(
        self,
        problem: Problem,
        draft: SolutionDraft,
        final_code: str,
        final_run,
        review: ReviewResult,
        test_rounds: list[TestRoundResult],
    ) -> tuple:
        rule_scorecard, rule_vote = build_rule_scorecard_and_vote(
            code=final_code,
            time_complexity=draft.time_complexity,
            space_complexity=draft.space_complexity,
            final_run=final_run,
            review=review,
        )

        score_result: ScoreAgentResult | None = None
        if self.settings.enable_score_agent:
            payload = self._build_score_payload(
                problem=problem,
                draft=draft,
                review=review,
                final_run=final_run,
                test_rounds=test_rounds,
                rule_scorecard=rule_scorecard,
            )
            score_result = self.score_agent.score(problem, payload)

        fused_scorecard, source = fuse_scorecard(
            rule_score=rule_scorecard,
            agent_score=score_result.scorecard if score_result else None,
            alpha=self.settings.score_fusion_alpha,
            confidence=score_result.confidence if score_result else 0.0,
            confidence_threshold=self.settings.score_confidence_threshold,
        )

        if score_result:
            score_result.source = source

        fused_vote = scorecard_to_vote(
            scorecard=fused_scorecard,
            review=review,
            final_run=final_run,
            code=final_code,
        )
        return fused_scorecard, fused_vote, rule_scorecard, rule_vote, score_result

    def _maybe_apply_revised_code(
        self,
        problem: Problem,
        current_code: str,
        current_base_run,
        review: ReviewResult,
        candidate_logger: EventLogger | None = None,
    ) -> tuple[str, object]:
        if not review.improved_code:
            return current_code, current_base_run

        revised_run = self.execution_service.run_solution(
            code=review.improved_code,
            function_name=problem.function_name,
            tests=problem.tests,
            timeout_seconds=self.agent_settings.timeout_seconds,
        )
        if revised_run.passed_count >= current_base_run.passed_count:
            if candidate_logger:
                candidate_logger.event(
                    "candidate.code_replaced",
                    status="ok",
                    reason="review_improved_code",
                    old_pass_count=current_base_run.passed_count,
                    new_pass_count=revised_run.passed_count,
                )
            return review.improved_code, revised_run
        if candidate_logger:
            candidate_logger.event(
                "candidate.code_kept",
                status="ok",
                reason="review_improved_code_not_better",
                old_pass_count=current_base_run.passed_count,
                new_pass_count=revised_run.passed_count,
            )
        return current_code, current_base_run

    def _run_test_loop(
        self,
        problem: Problem,
        draft: SolutionDraft,
        base_review: ReviewResult,
        current_code: str,
        current_base_run,
        candidate_dir: Path,
        candidate_logger: EventLogger,
    ) -> tuple[str, object, ReviewResult, list[TestRoundResult], list[str]]:
        test_rounds: list[TestRoundResult] = []
        warnings: list[str] = []
        review = base_review

        for round_index in range(max(0, self.agent_settings.max_test_rounds)):
            round_no = round_index + 1
            round_logger = candidate_logger.bind(round=round_no)
            round_logger.event("test.round.start", status="start")
            default_req = self._default_test_request()
            with round_logger.span("agent.reviewer.test_request", agent="reviewer"):
                request = self.reviewer.build_test_request(
                    problem=problem,
                    draft=draft,
                    review=review,
                    base_run=current_base_run,
                    round_index=round_index,
                    default_request=default_req,
                )

            if not request.should_generate:
                round_logger.event(
                    "test.round.end",
                    status="skipped",
                    reason=request.reason,
                    should_generate=False,
                )
                break

            round_dir = candidate_dir / f"test_round_{round_index + 1}"
            try:
                with round_logger.span("agent.test_agent.generate", agent="test_agent"):
                    bundle = self.test_agent.generate_tests(
                        problem=problem,
                        draft=draft,
                        request=request,
                        review=review,
                        workdir=round_dir,
                    )
            except Exception as exc:
                warning = f"round={round_no} test_generation_failed {type(exc).__name__}: {exc}"
                warnings.append(warning)
                bundle = GeneratedTestBundle(
                    schema_version="v1",
                    test_plan={
                        "enabled": False,
                        "reason": "test_generation_failed",
                    },
                    generator_script="",
                    tests=[],
                    warnings=[warning],
                )
                ext_run = RunResult(
                    results=[],
                    runtime_error=str(exc),
                    runtime_error_type="test_generation_failed",
                    elapsed_ms=0.0,
                )
                test_rounds.append(
                    TestRoundResult(
                        round_index=round_no,
                        request=request,
                        bundle=bundle,
                        run_result=ext_run,
                        review_after=review,
                    )
                )
                round_logger.event(
                    "test.round.end",
                    level="WARNING",
                    status="degraded",
                    should_generate=True,
                    reason="test_generation_failed",
                    error_type=type(exc).__name__,
                    error_msg=str(exc),
                )
                # 测试生成失败时，不中断整题流程，当前候选直接结束扩展测试闭环。
                break

            with round_logger.span(
                "test.exec.extended",
                agent="runner",
                total_tests=len(bundle.tests),
            ):
                ext_run = self.execution_service.run_solution(
                    code=current_code,
                    function_name=problem.function_name,
                    tests=bundle.tests,
                    timeout_seconds=self.agent_settings.timeout_seconds,
                )

            with round_logger.span("agent.reviewer.reassess", agent="reviewer"):
                review_after = self.reviewer.reassess_with_extended_tests(
                    problem=problem,
                    draft=draft,
                    review_before=review,
                    base_run=current_base_run,
                    ext_run=ext_run,
                    request=request,
                )

            # 若复审给出改进代码，则以基础样例+扩展样例综合通过数进行替换判定。
            if review_after.improved_code:
                with round_logger.span("test.exec.revised_base", agent="runner", total_tests=len(problem.tests)):
                    revised_base = self.execution_service.run_solution(
                        code=review_after.improved_code,
                        function_name=problem.function_name,
                        tests=problem.tests,
                        timeout_seconds=self.agent_settings.timeout_seconds,
                    )
                with round_logger.span("test.exec.revised_extended", agent="runner", total_tests=len(bundle.tests)):
                    revised_ext = self.execution_service.run_solution(
                        code=review_after.improved_code,
                        function_name=problem.function_name,
                        tests=bundle.tests,
                        timeout_seconds=self.agent_settings.timeout_seconds,
                    )
                old_total = current_base_run.passed_count + ext_run.passed_count
                new_total = revised_base.passed_count + revised_ext.passed_count
                if new_total >= old_total:
                    current_code = review_after.improved_code
                    current_base_run = revised_base
                    ext_run = revised_ext
                    round_logger.event(
                        "candidate.code_replaced",
                        status="ok",
                        old_total=old_total,
                        new_total=new_total,
                    )
                else:
                    round_logger.event(
                        "candidate.code_kept",
                        status="ok",
                        old_total=old_total,
                        new_total=new_total,
                    )

            test_rounds.append(
                TestRoundResult(
                    round_index=round_no,
                    request=request,
                    bundle=bundle,
                    run_result=ext_run,
                    review_after=review_after,
                )
            )

            review = review_after
            round_logger.event(
                "test.round.end",
                status="ok",
                should_generate=True,
                pass_count=ext_run.passed_count,
                total_tests=ext_run.total,
                next_action=review_after.next_action,
            )
            if review_after.next_action == "stop":
                break

        return current_code, current_base_run, review, test_rounds, warnings

    def _run_candidate(
        self,
        problem: Problem,
        profile: str,
        memories: list[RetrievedMemory],
        candidate_dir: Path,
    ) -> CandidateResult:
        solver_id = f"solver-{profile}"
        candidate_logger = self._run_logger.bind(candidate_id=solver_id, solver_profile=profile)
        candidate_logger.event("candidate.start", status="start")

        with candidate_logger.span("agent.solve", agent="solver"):
            draft = self.solver.solve(problem, solver_profile=profile, retrieved_memories=memories)

        with candidate_logger.span("test.exec.base", agent="runner", total_tests=len(problem.tests)):
            solver_run = self.execution_service.run_solution(
                code=draft.code,
                function_name=problem.function_name,
                tests=problem.tests,
                timeout_seconds=self.agent_settings.timeout_seconds,
            )
        candidate_logger.event(
            "test.exec.base.result",
            status="ok",
            pass_count=solver_run.passed_count,
            total_tests=solver_run.total,
            all_passed=solver_run.all_passed,
        )

        with candidate_logger.span("agent.review", agent="reviewer"):
            review = self.reviewer.review(problem, draft, solver_run)

        current_code, current_base_run = self._maybe_apply_revised_code(
            problem=problem,
            current_code=draft.code,
            current_base_run=solver_run,
            review=review,
            candidate_logger=candidate_logger,
        )

        (
            final_code,
            final_base_run,
            final_review,
            test_rounds,
            test_loop_warnings,
        ) = self._run_test_loop(
            problem=problem,
            draft=draft,
            base_review=review,
            current_code=current_code,
            current_base_run=current_base_run,
            candidate_dir=candidate_dir,
            candidate_logger=candidate_logger,
        )

        with candidate_logger.span("agent.score", agent="score_agent"):
            scorecard, vote, rule_scorecard, rule_vote, score_agent_result = self._score_candidate(
                problem=problem,
                draft=draft,
                final_code=final_code,
                final_run=final_base_run,
                review=final_review,
                test_rounds=test_rounds,
            )
        candidate_logger.event(
            "agent.score.result",
            status="ok",
            score_total=round(scorecard.total, 2),
            vote_total=round(vote.total_score, 2),
            score_source=score_agent_result.source if score_agent_result else "rule",
        )

        result = CandidateResult(
            solver_id=solver_id,
            solver_profile=profile,
            draft=draft,
            solver_run=solver_run,
            review=final_review,
            final_run=final_base_run,
            final_code=final_code,
            scorecard=scorecard,
            vote=vote,
            rule_scorecard=rule_scorecard,
            rule_vote=rule_vote,
            score_agent_result=score_agent_result,
            test_rounds=test_rounds,
            warnings=test_loop_warnings,
        )
        candidate_logger.event(
            "candidate.end",
            status="ok",
            pass_count=result.final_run.passed_count,
            total_tests=result.final_run.total,
            warnings=len(result.warnings),
            vote_total=round(result.vote.total_score, 2),
        )
        return result

    def _run_candidates(
        self,
        problem: Problem,
        profiles: list[str],
        memories: list[RetrievedMemory],
        output_dir: Path,
    ) -> list[CandidateResult]:
        candidates_dir = output_dir / "candidates"
        self._log(
            "candidates.start",
            status="start",
            profiles=profiles,
            profiles_count=len(profiles),
            serial_mode=self.settings.serial_llm_calls or len(profiles) == 1,
        )

        if len(profiles) == 1 or self.settings.serial_llm_calls:
            results: list[CandidateResult] = []
            for profile in profiles:
                candidate_dir = candidates_dir / f"solver-{profile}"
                results.append(self._run_candidate(problem, profile, memories, candidate_dir))
            self._log("candidates.end", status="ok", profiles_count=len(profiles), workers=1)
            return results

        workers = max(1, min(self.settings.max_solver_workers, len(profiles)))
        result_map: dict[str, CandidateResult] = {}
        with ThreadPoolExecutor(max_workers=workers) as pool:
            future_map = {
                pool.submit(
                    self._run_candidate,
                    problem,
                    profile,
                    memories,
                    candidates_dir / f"solver-{profile}",
                ): profile
                for profile in profiles
            }
            for future in as_completed(future_map):
                profile = future_map[future]
                result_map[profile] = future.result()

        # 维持与 profile 配置一致的输出顺序，便于对比实验复现。
        ordered = [result_map[profile] for profile in profiles]
        self._log("candidates.end", status="ok", profiles_count=len(profiles), workers=workers)
        return ordered

    @staticmethod
    def _extract_keywords(problem: Problem, note: NoteResult) -> list[str]:
        raw = "\n".join(
            [
                problem.slug,
                problem.title,
                problem.description,
                "\n".join(problem.constraints),
                note.template_card,
                "\n".join(note.trigger_signals),
                "\n".join(note.mistake_patterns),
            ]
        )
        tokens = re.findall(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]+", raw)
        uniq: list[str] = []
        seen: set[str] = set()
        for token in tokens:
            t = token.lower()
            if t in seen or len(t) <= 1:
                continue
            seen.add(t)
            uniq.append(token)
        return uniq[:80]

    def run_problem(self, problem_path: Path) -> ProblemRunSummary:
        problem = self.tool_service.load_problem(problem_path)

        run_id = f"{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}_{problem.slug}"
        output_dir = self.settings.outputs_dir / problem.slug / run_id
        output_dir.mkdir(parents=True, exist_ok=True)

        profiles = self._dedup_profiles(self.settings.solver_profiles)
        llm_call_mode = "serial" if self.settings.serial_llm_calls else "parallel"
        self._run_logger = create_run_event_logger(
            settings=self.settings,
            app_logger=self.app_logger,
            output_dir=output_dir,
            run_id=run_id,
            slug=problem.slug,
            backend=self.backend.backend_name,
            model=self.backend.model,
            llm_call_mode=llm_call_mode,
        )
        self.backend.set_event_logger(self._run_logger.bind(agent="llm"))
        self.tool_service.set_event_logger(
            self._run_logger.bind(agent="tool_executor", component="tool_executor")
        )
        if self.execution_service is not self.tool_service and hasattr(self.execution_service, "set_event_logger"):
            self.execution_service.set_event_logger(
                self._run_logger.bind(agent="execution", component="execution")
            )
        self._log(
            "run.start",
            status="start",
            problem_path=str(problem_path),
            title=problem.title,
            profiles=profiles,
            profiles_count=len(profiles),
            max_test_rounds=self.agent_settings.max_test_rounds,
        )

        try:
            with self._run_logger.span("rag.retrieve", agent="storage"):
                memories = self._query_memories(problem)
            self._log("rag.retrieve.result", status="ok", memory_hits=len(memories))

            candidates = self._run_candidates(problem, profiles, memories, output_dir)
            winner = choose_winner(candidates)
            self._log(
                "winner.selected",
                status="ok",
                winner_solver_id=winner.solver_id,
                winner_profile=winner.solver_profile,
                winner_vote=round(winner.vote.total_score, 2),
            )

            with self._run_logger.span("agent.note_writer", agent="note_writer", candidate_id=winner.solver_id):
                note_result = self.note_writer.write_note_result(
                    problem,
                    winner.final_code,
                    winner.review,
                    winner.final_run,
                )

            with self._run_logger.span("storage.trend_snapshot", agent="storage"):
                trend_snapshot = self.tool_service.score_trend(limit=max(1, self.settings.trend_window))

            with self._run_logger.span("artifacts.write", agent="storage"):
                self._write_artifacts(
                    output_dir=output_dir,
                    problem=problem,
                    memories=memories,
                    candidates=candidates,
                    winner=winner,
                    note_result=note_result,
                    trend_snapshot=trend_snapshot,
                )

            summary = ProblemRunSummary(
                run_id=run_id,
                slug=problem.slug,
                title=problem.title,
                backend=self.backend.backend_name,
                model=self.backend.model,
                solver_passed=winner.solver_run.all_passed,
                final_passed=winner.final_run.all_passed,
                solver_pass_count=winner.solver_run.passed_count,
                final_pass_count=winner.final_run.passed_count,
                total_tests=winner.final_run.total,
                output_dir=str(output_dir),
                winner_solver_id=winner.solver_id,
                candidates_count=len(candidates),
                winner_vote_total=round(winner.vote.total_score, 2),
            )

            with self._run_logger.span("storage.persist", agent="storage"):
                self.storage.record_run(
                    RunRecord(
                        run_id=summary.run_id,
                        slug=summary.slug,
                        title=summary.title,
                        backend=summary.backend,
                        model=summary.model,
                        solver_passed=summary.solver_passed,
                        final_passed=summary.final_passed,
                        solver_pass_count=summary.solver_pass_count,
                        final_pass_count=summary.final_pass_count,
                        total_tests=summary.total_tests,
                        output_dir=summary.output_dir,
                    )
                )

                note_path = str(output_dir / "note.md")
                self.storage.record_note(summary.run_id, summary.slug, note_path)

                for item in candidates:
                    self.storage.record_scorecard(
                        run_id=summary.run_id,
                        slug=summary.slug,
                        solver_id=item.solver_id,
                        is_winner=(item.solver_id == winner.solver_id),
                        scorecard=item.scorecard,
                        vote=item.vote,
                        pass_count=item.final_run.passed_count,
                        total_tests=item.final_run.total,
                    )

                keywords = self._extract_keywords(problem, note_result)
                self.storage.add_memory(
                    slug=problem.slug,
                    title=problem.title,
                    keywords=keywords,
                    template_card=note_result.template_card,
                    reflection=note_result.reflection,
                    mistake_patterns=note_result.mistake_patterns,
                    trigger_signals=note_result.trigger_signals,
                    code_snippet=winner.final_code,
                )

            self._log(
                "run.end",
                status="ok",
                final_passed=summary.final_passed,
                final_pass_count=summary.final_pass_count,
                total_tests=summary.total_tests,
                winner_solver_id=summary.winner_solver_id,
                winner_vote_total=summary.winner_vote_total,
                output_dir=summary.output_dir,
            )
            return summary
        except Exception as exc:
            self._log(
                "run.end",
                level="ERROR",
                status="error",
                error_type=type(exc).__name__,
                error_msg=str(exc),
            )
            raise
        finally:
            self.backend.set_event_logger(None)
            self.tool_service.set_event_logger(None)
            if self.execution_service is not self.tool_service and hasattr(self.execution_service, "set_event_logger"):
                self.execution_service.set_event_logger(None)
            self._run_logger = NOOP_EVENT_LOGGER

    def _write_candidate_files(self, base_dir: Path, item: CandidateResult) -> None:
        base_dir.mkdir(parents=True, exist_ok=True)
        (base_dir / "solution.py").write_text(item.final_code, encoding="utf-8")
        (base_dir / "solver.json").write_text(
            json.dumps(item.draft.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (base_dir / "review.json").write_text(
            json.dumps(item.review.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (base_dir / "scorecard.json").write_text(
            json.dumps(item.scorecard.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (base_dir / "vote.json").write_text(
            json.dumps(item.vote.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (base_dir / "score_rule.json").write_text(
            json.dumps(item.rule_scorecard.to_dict() if item.rule_scorecard else {}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (base_dir / "vote_rule.json").write_text(
            json.dumps(item.rule_vote.to_dict() if item.rule_vote else {}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (base_dir / "score_agent.json").write_text(
            json.dumps(item.score_agent_result.to_dict() if item.score_agent_result else {}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (base_dir / "test_rounds.json").write_text(
            json.dumps([r.to_dict() for r in item.test_rounds], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (base_dir / "run.json").write_text(
            json.dumps(
                {
                    "solver_run": item.solver_run.to_dict(),
                    "final_run": item.final_run.to_dict(),
                    "warnings": item.warnings,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    def _write_artifacts(
        self,
        output_dir: Path,
        problem: Problem,
        memories: list[RetrievedMemory],
        candidates: list[CandidateResult],
        winner: CandidateResult,
        note_result: NoteResult,
        trend_snapshot: list[dict[str, object]],
    ) -> None:
        (output_dir / "solution.py").write_text(winner.final_code, encoding="utf-8")
        (output_dir / "solver.json").write_text(
            json.dumps(winner.draft.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (output_dir / "review.json").write_text(
            json.dumps(winner.review.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (output_dir / "scorecard.json").write_text(
            json.dumps(winner.scorecard.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (output_dir / "vote.json").write_text(
            json.dumps(winner.vote.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (output_dir / "score_rule.json").write_text(
            json.dumps(winner.rule_scorecard.to_dict() if winner.rule_scorecard else {}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (output_dir / "vote_rule.json").write_text(
            json.dumps(winner.rule_vote.to_dict() if winner.rule_vote else {}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (output_dir / "score_agent.json").write_text(
            json.dumps(
                winner.score_agent_result.to_dict() if winner.score_agent_result else {},
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        (output_dir / "note.md").write_text(note_result.markdown, encoding="utf-8")
        (output_dir / "note.json").write_text(
            json.dumps(note_result.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
        )

        candidates_dir = output_dir / "candidates"
        for item in candidates:
            self._write_candidate_files(candidates_dir / item.solver_id, item)

        summary_payload = {
            "schema_version": "v1",
            "llm_call_mode": "serial" if self.settings.serial_llm_calls else "parallel",
            "logs": {
                "run_jsonl": str(output_dir / "logs" / "run.jsonl") if self.settings.log_jsonl_per_run else None
            },
            "problem": problem.to_prompt_payload(),
            "winner_solver_id": winner.solver_id,
            "winner_profile": winner.solver_profile,
            "winner_vote": winner.vote.to_dict(),
            "winner_scorecard": winner.scorecard.to_dict(),
            "winner_rule_scorecard": winner.rule_scorecard.to_dict() if winner.rule_scorecard else None,
            "winner_score_agent": winner.score_agent_result.to_dict() if winner.score_agent_result else None,
            "solver_run": winner.solver_run.to_dict(),
            "final_run": winner.final_run.to_dict(),
            "test_rounds": [item.to_dict() for item in winner.test_rounds],
            "retrieved_memories": [item.to_prompt_payload() for item in memories],
            "candidates": [
                {
                    "solver_id": item.solver_id,
                    "solver_profile": item.solver_profile,
                    "pass": f"{item.final_run.passed_count}/{item.final_run.total}",
                    "vote_total": round(item.vote.total_score, 2),
                    "score_total": round(item.scorecard.total, 2),
                    "time_complexity": item.draft.time_complexity,
                    "test_rounds": len(item.test_rounds),
                    "score_source": item.score_agent_result.source if item.score_agent_result else "rule",
                    "warnings": item.warnings,
                }
                for item in candidates
            ],
            "trend_snapshot": trend_snapshot,
        }
        (output_dir / "run_summary.json").write_text(
            json.dumps(summary_payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
