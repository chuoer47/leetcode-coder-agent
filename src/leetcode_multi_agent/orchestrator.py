from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .agents import NoteWriterAgent, ReviewerAgent, ScoreAgent, SolverAgent, TestAgent
from .config import Settings
from .llm import LLMError, OpenAICompatibleBackend, StubBackend
from .models import (
    CandidateResult,
    NoteResult,
    Problem,
    RetrievedMemory,
    ReviewResult,
    ScoreAgentResult,
    SolutionDraft,
    TestGenerationRequest,
    TestRoundResult,
)
from .scoring import (
    build_rule_scorecard_and_vote,
    choose_winner,
    fuse_scorecard,
    scorecard_to_vote,
)
from .storage import RunRecord, SQLiteStorage
from .tools.code_runner import run_python_solution


@dataclass
class ProblemRunSummary:
    run_id: str
    slug: str
    title: str
    backend: str
    model: str
    solver_passed: bool
    final_passed: bool
    solver_pass_count: int
    final_pass_count: int
    total_tests: int
    output_dir: str
    winner_solver_id: str
    candidates_count: int
    winner_vote_total: float


class MultiAgentOrchestrator:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.backend = self._build_backend(settings)
        self.storage = SQLiteStorage(settings.db_path)

        self.solver = SolverAgent(self.backend, temperature=settings.temperature)
        self.reviewer = ReviewerAgent(self.backend, temperature=settings.temperature)
        self.test_agent = TestAgent(self.backend, temperature=settings.temperature)
        self.score_agent = ScoreAgent(self.backend, temperature=settings.temperature)
        self.note_writer = NoteWriterAgent(self.backend, temperature=settings.temperature)

        stub_backend = StubBackend()
        self.stub_solver = SolverAgent(stub_backend, temperature=0.0)
        self.stub_reviewer = ReviewerAgent(stub_backend, temperature=0.0)
        self.stub_test_agent = TestAgent(stub_backend, temperature=0.0)
        self.stub_score_agent = ScoreAgent(stub_backend, temperature=0.0)
        self.stub_note_writer = NoteWriterAgent(stub_backend, temperature=0.0)

    def _build_backend(self, settings: Settings):
        if settings.backend == "stub":
            return StubBackend()
        if settings.backend == "openai":
            return OpenAICompatibleBackend(
                api_key=settings.api_key,
                base_url=settings.base_url,
                model=settings.model,
                timeout_seconds=settings.api_timeout_seconds,
                max_retries=settings.api_max_retries,
            )
        raise LLMError(f"Unsupported backend: {settings.backend}")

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
        return self.storage.retrieve_memories(query_text=query_text, top_k=max(1, self.settings.rag_top_k))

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
            max_cases=self.settings.generated_test_max_cases,
            seed=self.settings.generated_test_seed,
            max_generation_seconds=self.settings.generated_test_timeout_seconds,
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

    def _build_score_payload(
        self,
        problem: Problem,
        draft: SolutionDraft,
        review: ReviewResult,
        final_run,
        test_rounds: list[TestRoundResult],
        rule_scorecard,
    ) -> dict:
        base_ratio, ext_ratio = self._combine_score(final_run, test_rounds)
        return {
            "schema_version": "v1",
            "problem": problem.to_prompt_payload(),
            "time_complexity": draft.time_complexity,
            "space_complexity": draft.space_complexity,
            "base_pass_ratio": base_ratio,
            "ext_pass_ratio": ext_ratio,
            "risk_score": review.risk_score,
            "risk_level": review.risk_level,
            "readability_hint": rule_scorecard.readability,
            "base_elapsed_ms": final_run.elapsed_ms,
            "ext_elapsed_ms_max": self._extract_max_elapsed_ms(test_rounds),
            "test_rounds": [item.to_dict() for item in test_rounds],
        }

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
            try:
                score_result = self.score_agent.score(problem, payload)
            except Exception:
                score_result = self.stub_score_agent.score(problem, payload)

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
    ) -> tuple[str, object]:
        if not review.improved_code:
            return current_code, current_base_run

        revised_run = run_python_solution(
            code=review.improved_code,
            function_name=problem.function_name,
            tests=problem.tests,
            timeout_seconds=self.settings.timeout_seconds,
        )
        if revised_run.passed_count >= current_base_run.passed_count:
            return review.improved_code, revised_run
        return current_code, current_base_run

    def _run_test_loop(
        self,
        problem: Problem,
        draft: SolutionDraft,
        base_review: ReviewResult,
        current_code: str,
        current_base_run,
        candidate_dir: Path,
    ) -> tuple[str, object, ReviewResult, list[TestRoundResult], list[str]]:
        test_rounds: list[TestRoundResult] = []
        warnings: list[str] = []
        review = base_review

        for round_index in range(max(0, self.settings.max_test_rounds)):
            default_req = self._default_test_request()
            try:
                request = self.reviewer.build_test_request(
                    problem=problem,
                    draft=draft,
                    review=review,
                    base_run=current_base_run,
                    round_index=round_index,
                    default_request=default_req,
                )
            except Exception as exc:
                warnings.append(f"Reviewer 测试请求失败，回退 stub：{type(exc).__name__}: {exc}")
                request = self.stub_reviewer.build_test_request(
                    problem=problem,
                    draft=draft,
                    review=review,
                    base_run=current_base_run,
                    round_index=round_index,
                    default_request=default_req,
                )

            if not request.should_generate:
                break

            round_dir = candidate_dir / f"test_round_{round_index + 1}"
            try:
                bundle = self.test_agent.generate_tests(
                    problem=problem,
                    draft=draft,
                    request=request,
                    review=review,
                    workdir=round_dir,
                )
            except Exception as exc:
                warnings.append(f"TestAgent 失败，回退 stub：{type(exc).__name__}: {exc}")
                bundle = self.stub_test_agent.generate_tests(
                    problem=problem,
                    draft=draft,
                    request=request,
                    review=review,
                    workdir=round_dir,
                )

            ext_run = run_python_solution(
                code=current_code,
                function_name=problem.function_name,
                tests=bundle.tests,
                timeout_seconds=self.settings.timeout_seconds,
            )

            try:
                review_after = self.reviewer.reassess_with_extended_tests(
                    problem=problem,
                    draft=draft,
                    review_before=review,
                    base_run=current_base_run,
                    ext_run=ext_run,
                    request=request,
                )
            except Exception as exc:
                warnings.append(f"Reviewer 复审失败，回退 stub：{type(exc).__name__}: {exc}")
                review_after = self.stub_reviewer.reassess_with_extended_tests(
                    problem=problem,
                    draft=draft,
                    review_before=review,
                    base_run=current_base_run,
                    ext_run=ext_run,
                    request=request,
                )

            # 若复审给出改进代码，则以基础样例+扩展样例综合通过数进行替换判定。
            if review_after.improved_code:
                revised_base = run_python_solution(
                    code=review_after.improved_code,
                    function_name=problem.function_name,
                    tests=problem.tests,
                    timeout_seconds=self.settings.timeout_seconds,
                )
                revised_ext = run_python_solution(
                    code=review_after.improved_code,
                    function_name=problem.function_name,
                    tests=bundle.tests,
                    timeout_seconds=self.settings.timeout_seconds,
                )
                old_total = current_base_run.passed_count + ext_run.passed_count
                new_total = revised_base.passed_count + revised_ext.passed_count
                if new_total >= old_total:
                    current_code = review_after.improved_code
                    current_base_run = revised_base
                    ext_run = revised_ext

            test_rounds.append(
                TestRoundResult(
                    round_index=round_index + 1,
                    request=request,
                    bundle=bundle,
                    run_result=ext_run,
                    review_after=review_after,
                )
            )

            review = review_after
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
        warnings: list[str] = []
        solver_id = f"solver-{profile}"

        try:
            draft = self.solver.solve(problem, solver_profile=profile, retrieved_memories=memories)
            if not draft.code.strip():
                raise ValueError("模型返回空代码")
        except Exception as exc:
            warnings.append(f"Solver 回退到 stub：{type(exc).__name__}: {exc}")
            draft = self.stub_solver.solve(problem, solver_profile=profile, retrieved_memories=memories)

        solver_run = run_python_solution(
            code=draft.code,
            function_name=problem.function_name,
            tests=problem.tests,
            timeout_seconds=self.settings.timeout_seconds,
        )

        try:
            review = self.reviewer.review(problem, draft, solver_run)
        except Exception as exc:
            warnings.append(f"Reviewer 回退到 stub：{type(exc).__name__}: {exc}")
            review = self.stub_reviewer.review(problem, draft, solver_run)

        current_code, current_base_run = self._maybe_apply_revised_code(
            problem=problem,
            current_code=draft.code,
            current_base_run=solver_run,
            review=review,
        )

        (
            final_code,
            final_base_run,
            final_review,
            test_rounds,
            loop_warnings,
        ) = self._run_test_loop(
            problem=problem,
            draft=draft,
            base_review=review,
            current_code=current_code,
            current_base_run=current_base_run,
            candidate_dir=candidate_dir,
        )
        warnings.extend(loop_warnings)

        scorecard, vote, rule_scorecard, rule_vote, score_agent_result = self._score_candidate(
            problem=problem,
            draft=draft,
            final_code=final_code,
            final_run=final_base_run,
            review=final_review,
            test_rounds=test_rounds,
        )

        return CandidateResult(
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
            warnings=warnings,
        )

    def _build_failed_candidate(self, problem: Problem, profile: str, error_msg: str) -> CandidateResult:
        draft = SolutionDraft(
            approach=f"候选执行失败，回退错误：{error_msg}",
            time_complexity="unknown",
            space_complexity="unknown",
            code=f"def {problem.function_name}(*args, **kwargs):\n    raise RuntimeError('candidate failed')\n",
            solver_profile=profile,
        )
        failed_run = run_python_solution(
            code=draft.code,
            function_name=problem.function_name,
            tests=problem.tests,
            timeout_seconds=self.settings.timeout_seconds,
        )
        review = ReviewResult(
            decision="revise",
            rationale="候选在并行流程中异常终止，已标记为失败。",
            issues=[error_msg],
            improved_code=None,
            risk_level="high",
            risk_score=95.0,
            risk_tags=["系统异常"],
            next_action="stop",
        )
        scorecard, vote, rule_scorecard, rule_vote, score_agent_result = self._score_candidate(
            problem=problem,
            draft=draft,
            final_code=draft.code,
            final_run=failed_run,
            review=review,
            test_rounds=[],
        )
        return CandidateResult(
            solver_id=f"solver-{profile}",
            solver_profile=profile,
            draft=draft,
            solver_run=failed_run,
            review=review,
            final_run=failed_run,
            final_code=draft.code,
            scorecard=scorecard,
            vote=vote,
            rule_scorecard=rule_scorecard,
            rule_vote=rule_vote,
            score_agent_result=score_agent_result,
            test_rounds=[],
            warnings=[f"候选异常：{error_msg}"],
        )

    def _run_candidates(
        self,
        problem: Problem,
        profiles: list[str],
        memories: list[RetrievedMemory],
        output_dir: Path,
    ) -> list[CandidateResult]:
        candidates_dir = output_dir / "candidates"

        if len(profiles) == 1 or self.settings.serial_llm_calls:
            results: list[CandidateResult] = []
            for profile in profiles:
                candidate_dir = candidates_dir / f"solver-{profile}"
                try:
                    results.append(self._run_candidate(problem, profile, memories, candidate_dir))
                except Exception as exc:
                    results.append(self._build_failed_candidate(problem, profile, f"{type(exc).__name__}: {exc}"))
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
                try:
                    result_map[profile] = future.result()
                except Exception as exc:
                    result_map[profile] = self._build_failed_candidate(problem, profile, f"{type(exc).__name__}: {exc}")

        # 维持与 profile 配置一致的输出顺序，便于对比实验复现。
        return [result_map[profile] for profile in profiles]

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
        problem = Problem.from_file(problem_path)

        run_id = f"{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}_{problem.slug}"
        output_dir = self.settings.outputs_dir / problem.slug / run_id
        output_dir.mkdir(parents=True, exist_ok=True)

        profiles = self._dedup_profiles(self.settings.solver_profiles)
        memories = self._query_memories(problem)
        candidates = self._run_candidates(problem, profiles, memories, output_dir)
        winner = choose_winner(candidates)

        try:
            note_result = self.note_writer.write_note_result(problem, winner.final_code, winner.review, winner.final_run)
        except Exception as exc:
            fallback_review = winner.review
            fallback_review.issues = [*fallback_review.issues, f"NoteWriter 回退：{type(exc).__name__}: {exc}"]
            note_result = self.stub_note_writer.write_note_result(
                problem,
                winner.final_code,
                fallback_review,
                winner.final_run,
            )

        trend_snapshot = self.storage.list_score_trend(limit=max(1, self.settings.trend_window))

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

        return summary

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
