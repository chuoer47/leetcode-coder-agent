from __future__ import annotations

from pathlib import Path
from typing import Any

from ..models import GeneratedTestBundle, Problem, ReviewResult, SolutionDraft, TestCase, TestGenerationRequest
from ..prompts import TEST_AGENT_SYSTEM_PROMPT, build_test_agent_user_prompt
from ..tools import run_test_generator_script, write_tests_jsonl
from .base import BaseAgent


class TestAgent(BaseAgent):
    def generate_tests(
        self,
        problem: Problem,
        draft: SolutionDraft,
        request: TestGenerationRequest,
        review: ReviewResult,
        workdir: Path,
        sandbox_settings: Any | None = None,
    ) -> GeneratedTestBundle:
        if not request.should_generate:
            return GeneratedTestBundle(
                schema_version="v1",
                test_plan={"enabled": False, "reason": request.reason},
                generator_script="",
                tests=[],
                warnings=[],
            )

        response = self.backend.chat_json(
            system_prompt=TEST_AGENT_SYSTEM_PROMPT,
            user_prompt=build_test_agent_user_prompt(problem, draft, request, review),
            temperature=self.temperature,
            metadata={
                "agent": "test_agent",
                "operation": "generate_tests",
                "problem_slug": problem.slug,
                "priority": request.priority,
            },
        )
        test_plan = response.get("test_plan", {})
        if not isinstance(test_plan, dict):
            raise ValueError("TestAgent test_plan 字段必须是对象")
        script = str(response.get("generator_script", "")).strip()
        if not script:
            raise ValueError("TestAgent 未返回 generator_script")

        workdir.mkdir(parents=True, exist_ok=True)
        script_path = workdir / "gen_tests.py"
        dataset_path = workdir / "generated_tests.jsonl"
        script_path.write_text(script, encoding="utf-8")

        raw_tests, script_error = run_test_generator_script(
            script_path=script_path,
            timeout_seconds=request.max_generation_seconds,
            settings=sandbox_settings,
        )
        if script_error:
            raise RuntimeError(f"测试生成脚本执行失败: {script_error}")
        if not raw_tests:
            raise RuntimeError("测试生成脚本未产出任何样例")

        max_cases = max(1, request.max_cases)
        raw_tests = raw_tests[:max_cases]
        write_tests_jsonl(raw_tests, dataset_path)

        tests = [TestCase.from_dict(item) for item in raw_tests]
        return GeneratedTestBundle(
            schema_version="v1",
            test_plan=test_plan,
            generator_script=script,
            tests=tests,
            script_path=str(script_path),
            dataset_path=str(dataset_path),
            warnings=[],
        )
