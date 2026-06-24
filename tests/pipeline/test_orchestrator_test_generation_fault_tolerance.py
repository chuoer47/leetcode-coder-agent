from __future__ import annotations

import json
from pathlib import Path

from multi_agent.config import Settings
from multi_agent.llm.backend import BaseLLMBackend
from multi_agent.orchestrator import MultiAgentOrchestrator
from multi_agent.prompts import load_prompt_with_schema

SOLVER_SYSTEM_PROMPT = load_prompt_with_schema("solver_system")
REVIEWER_SYSTEM_PROMPT = load_prompt_with_schema("reviewer_system")
REVIEWER_TEST_REQUEST_PROMPT = load_prompt_with_schema("reviewer_test_request")
TEST_AGENT_SYSTEM_PROMPT = load_prompt_with_schema("test_agent_system")
SCORE_AGENT_SYSTEM_PROMPT = load_prompt_with_schema("score_agent_system")
NOTE_SYSTEM_PROMPT = load_prompt_with_schema("note_system")


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class _Backend(BaseLLMBackend):
    backend_name = "openai"

    def __init__(self) -> None:
        super().__init__(model="fake-qwen")

    def chat_json(self, system_prompt: str, user_prompt: str, temperature: float = 0.2, metadata=None) -> dict:
        _ = user_prompt
        if system_prompt == SOLVER_SYSTEM_PROMPT:
            return {
                "schema_version": "v1",
                "approach": "hash",
                "time_complexity": "O(n)",
                "space_complexity": "O(n)",
                "code": (
                    "def two_sum(nums: list[int], target: int) -> list[int]:\n"
                    "    mapping = {}\n"
                    "    for i, v in enumerate(nums):\n"
                    "        need = target - v\n"
                    "        if need in mapping:\n"
                    "            return [mapping[need], i]\n"
                    "        mapping[v] = i\n"
                    "    return []\n"
                ),
            }
        if system_prompt == REVIEWER_SYSTEM_PROMPT:
            return {
                "schema_version": "v1",
                "decision": "accept",
                "rationale": "先进入扩展测试",
                "issues": [],
                "improved_code": None,
                "risk_level": "low",
                "risk_score": 10,
                "risk_tags": ["base_pass"],
                "next_action": "retest",
            }
        if system_prompt == REVIEWER_TEST_REQUEST_PROMPT:
            return {
                "schema_version": "v1",
                "should_generate": True,
                "reason": "扩展测试",
                "priority": "medium",
                "focus_categories": ["large"],
                "max_cases": 10,
                "seed": 42,
                "max_generation_seconds": 2,
            }
        if system_prompt == TEST_AGENT_SYSTEM_PROMPT:
            return {
                "schema_version": "v1",
                "test_plan": {"strategy": "large"},
                "generator_script": "print('[]')",
            }
        if system_prompt == SCORE_AGENT_SYSTEM_PROMPT:
            return {
                "schema_version": "v1",
                "confidence": 0.9,
                "rationale": {"summary": "ok"},
                "scores": {
                    "correctness": 95,
                    "efficiency": 90,
                    "robustness": 90,
                    "readability": 88,
                    "total": 91,
                },
            }
        if system_prompt == NOTE_SYSTEM_PROMPT:
            return {
                "schema_version": "v1",
                "template_card": "哈希模板",
                "reflection": "先正确后优化",
                "mistake_patterns": ["边界"],
                "trigger_signals": ["两数求和"],
            }
        raise ValueError("unknown prompt")


def test_orchestrator_continues_when_test_generation_fails(tmp_path: Path, monkeypatch) -> None:
    settings = Settings(
        backend="openai",
        model="fake-qwen",
        api_key="ollama",
        base_url="http://localhost:11434/v1",
        solver_profiles=["baseline"],
        serial_llm_calls=True,
        max_solver_workers=1,
        rag_top_k=2,
        enable_rag=True,
        max_test_rounds=1,
        generated_test_max_cases=10,
        sandbox_backend="process",
        data_dir=tmp_path / "data",
        outputs_dir=tmp_path / "outputs",
        db_path=tmp_path / "data" / "practice.db",
    )
    orchestrator = MultiAgentOrchestrator(settings, backend=_Backend())

    def _raise_gen_error(*_args, **_kwargs):
        raise RuntimeError("测试生成脚本执行失败[timeout]: generation timeout")

    monkeypatch.setattr(orchestrator.test_agent, "generate_tests", _raise_gen_error)

    summary = orchestrator.run_problem(PROJECT_ROOT / "examples" / "problems" / "two_sum.json")
    assert summary.final_passed is True

    summary_payload = json.loads((Path(summary.output_dir) / "run_summary.json").read_text(encoding="utf-8"))
    assert summary_payload["candidates"][0]["warnings"]

    rounds = json.loads(
        (Path(summary.output_dir) / "candidates" / "solver-baseline" / "test_rounds.json").read_text(encoding="utf-8")
    )
    assert len(rounds) == 1
    assert rounds[0]["run_result"]["runtime_error_type"] == "test_generation_failed"
