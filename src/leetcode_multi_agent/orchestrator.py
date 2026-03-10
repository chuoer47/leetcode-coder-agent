from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .agents import NoteWriterAgent, ReviewerAgent, SolverAgent
from .config import Settings
from .llm import LLMError, OpenAICompatibleBackend, StubBackend
from .models import Problem, ReviewResult, RunResult, SolutionDraft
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


class MultiAgentOrchestrator:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.backend = self._build_backend(settings)
        self.storage = SQLiteStorage(settings.db_path)

        self.solver = SolverAgent(self.backend, temperature=settings.temperature)
        self.reviewer = ReviewerAgent(self.backend, temperature=settings.temperature)
        self.note_writer = NoteWriterAgent(self.backend, temperature=settings.temperature)
        self.stub_solver = SolverAgent(StubBackend(), temperature=0.0)
        self.stub_reviewer = ReviewerAgent(StubBackend(), temperature=0.0)
        self.stub_note_writer = NoteWriterAgent(StubBackend(), temperature=0.0)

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

    def run_problem(self, problem_path: Path) -> ProblemRunSummary:
        problem = Problem.from_file(problem_path)
        warnings: list[str] = []

        run_id = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{problem.slug}"
        output_dir = self.settings.outputs_dir / problem.slug / run_id
        output_dir.mkdir(parents=True, exist_ok=True)

        try:
            draft = self.solver.solve(problem)
        except Exception as exc:
            warnings.append(f"Solver fallback to stub due to: {type(exc).__name__}: {exc}")
            draft = self.stub_solver.solve(problem)
        solver_run = run_python_solution(
            code=draft.code,
            function_name=problem.function_name,
            tests=problem.tests,
            timeout_seconds=self.settings.timeout_seconds,
        )

        try:
            review = self.reviewer.review(problem, draft, solver_run)
        except Exception as exc:
            warnings.append(f"Reviewer fallback to stub due to: {type(exc).__name__}: {exc}")
            review = self.stub_reviewer.review(problem, draft, solver_run)

        final_code = draft.code
        final_run = solver_run
        if review.improved_code:
            revised_run = run_python_solution(
                code=review.improved_code,
                function_name=problem.function_name,
                tests=problem.tests,
                timeout_seconds=self.settings.timeout_seconds,
            )
            if revised_run.passed_count >= solver_run.passed_count:
                final_code = review.improved_code
                final_run = revised_run

        try:
            note_md = self.note_writer.write_note(problem, final_code, review, final_run)
        except Exception as exc:
            warnings.append(f"NoteWriter fallback to stub due to: {type(exc).__name__}: {exc}")
            note_md = self.stub_note_writer.write_note(problem, final_code, review, final_run)

        self._write_artifacts(
            output_dir=output_dir,
            problem=problem,
            draft=draft,
            review=review,
            solver_run=solver_run,
            final_run=final_run,
            final_code=final_code,
            note_markdown=note_md,
            warnings=warnings,
        )

        summary = ProblemRunSummary(
            run_id=run_id,
            slug=problem.slug,
            title=problem.title,
            backend=self.backend.backend_name,
            model=self.backend.model,
            solver_passed=solver_run.all_passed,
            final_passed=final_run.all_passed,
            solver_pass_count=solver_run.passed_count,
            final_pass_count=final_run.passed_count,
            total_tests=final_run.total,
            output_dir=str(output_dir),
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
        self.storage.record_note(summary.run_id, summary.slug, str(output_dir / "note.md"))
        return summary

    def _write_artifacts(
        self,
        output_dir: Path,
        problem: Problem,
        draft: SolutionDraft,
        review: ReviewResult,
        solver_run: RunResult,
        final_run: RunResult,
        final_code: str,
        note_markdown: str,
        warnings: list[str],
    ) -> None:
        (output_dir / "solution.py").write_text(final_code, encoding="utf-8")
        (output_dir / "solver.json").write_text(
            json.dumps(draft.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (output_dir / "review.json").write_text(
            json.dumps(review.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
        )

        summary_payload = {
            "problem": problem.to_prompt_payload(),
            "solver_run": solver_run.to_dict(),
            "final_run": final_run.to_dict(),
            "review_decision": review.decision,
            "warnings": warnings,
        }
        (output_dir / "run_summary.json").write_text(
            json.dumps(summary_payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (output_dir / "note.md").write_text(note_markdown, encoding="utf-8")
