import json
from pathlib import Path

from multi_agent.config import Settings
from multi_agent.llm.backend import BaseLLMBackend
from multi_agent.orchestrator import MultiAgentOrchestrator
from multi_agent.prompts import load_prompt_with_schema

SOLVER_SYSTEM_PROMPT = load_prompt_with_schema("solver_system")
REVIEWER_SYSTEM_PROMPT = load_prompt_with_schema("reviewer_system")
REVIEWER_TEST_REQUEST_PROMPT = load_prompt_with_schema("reviewer_test_request")
REVIEWER_REASSESS_PROMPT = load_prompt_with_schema("reviewer_reassess")
TEST_AGENT_SYSTEM_PROMPT = load_prompt_with_schema("test_agent_system")
SCORE_AGENT_SYSTEM_PROMPT = load_prompt_with_schema("score_agent_system")
NOTE_SYSTEM_PROMPT = load_prompt_with_schema("note_system")


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class FakeBackend(BaseLLMBackend):
    backend_name = "openai"

    def __init__(self) -> None:
        super().__init__(model="fake-qwen")

    def chat_json(self, system_prompt: str, user_prompt: str, temperature: float = 0.2, metadata=None) -> dict:
        payload = json.loads(user_prompt)
        if system_prompt == SOLVER_SYSTEM_PROMPT:
            return self._solve(payload)
        if system_prompt == REVIEWER_SYSTEM_PROMPT:
            return {
                "schema_version": "v1",
                "decision": "accept",
                "rationale": "基础样例通过，先进入扩展测试",
                "issues": [],
                "improved_code": None,
                "risk_level": "low",
                "risk_score": 12,
                "risk_tags": ["base_pass"],
                "next_action": "retest",
            }
        if system_prompt == REVIEWER_TEST_REQUEST_PROMPT:
            return {
                "schema_version": "v1",
                "should_generate": True,
                "reason": "执行一轮扩展测试",
                "priority": "medium",
                "focus_categories": ["edge", "random"],
                "max_cases": 20,
                "seed": 42,
                "max_generation_seconds": 8,
            }
        if system_prompt == TEST_AGENT_SYSTEM_PROMPT:
            tests = payload["problem"]["tests"]
            script = "import json\n" f"tests={repr(tests)}\n" "print(json.dumps(tests, ensure_ascii=False))\n"
            return {
                "schema_version": "v1",
                "test_plan": {"strategy": "replay_problem_tests"},
                "generator_script": script,
            }
        if system_prompt == REVIEWER_REASSESS_PROMPT:
            return {
                "schema_version": "v1",
                "decision": "accept",
                "rationale": "扩展测试稳定，停止复测",
                "issues": [],
                "improved_code": None,
                "risk_level": "low",
                "risk_score": 8,
                "risk_tags": ["ext_pass"],
                "next_action": "stop",
            }
        if system_prompt == SCORE_AGENT_SYSTEM_PROMPT:
            return {
                "schema_version": "v1",
                "confidence": 0.9,
                "rationale": {"summary": "测试通过"},
                "scores": {
                    "correctness": 98,
                    "efficiency": 95,
                    "robustness": 94,
                    "readability": 90,
                    "total": 95,
                },
            }
        if system_prompt == NOTE_SYSTEM_PROMPT:
            return {
                "schema_version": "v1",
                "template_card": "双指针/哈希模板",
                "reflection": "先保证正确性，再优化复杂度",
                "mistake_patterns": ["边界遗漏"],
                "trigger_signals": ["看到求和优先哈希"],
            }
        raise ValueError("unknown system prompt")

    def _solve(self, payload: dict) -> dict:
        slug = payload["problem"]["slug"]
        profile = payload.get("solver_profile", "baseline")
        if slug == "two-sum":
            if profile == "conservative":
                return {
                    "schema_version": "v1",
                    "approach": "双循环",
                    "time_complexity": "O(n^2)",
                    "space_complexity": "O(1)",
                    "code": (
                        "def two_sum(nums: list[int], target: int) -> list[int]:\n"
                        "    n = len(nums)\n"
                        "    for i in range(n):\n"
                        "        for j in range(i + 1, n):\n"
                        "            if nums[i] + nums[j] == target:\n"
                        "                return [i, j]\n"
                        "    return []\n"
                    ),
                }
            return {
                "schema_version": "v1",
                "approach": "哈希表",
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
        if slug == "binary-search":
            return {
                "schema_version": "v1",
                "approach": "二分",
                "time_complexity": "O(log n)",
                "space_complexity": "O(1)",
                "code": (
                    "def search(nums: list[int], target: int) -> int:\n"
                    "    left, right = 0, len(nums) - 1\n"
                    "    while left <= right:\n"
                    "        mid = left + (right - left) // 2\n"
                    "        if nums[mid] == target:\n"
                    "            return mid\n"
                    "        if nums[mid] < target:\n"
                    "            left = mid + 1\n"
                    "        else:\n"
                    "            right = mid - 1\n"
                    "    return -1\n"
                ),
            }
        raise ValueError(f"unsupported slug: {slug}")


def test_orchestrator_pipeline_two_sum(tmp_path: Path) -> None:
    settings = Settings(
        backend="openai",
        model="fake-qwen",
        api_key="ollama",
        base_url="http://localhost:11434/v1",
        solver_profiles=["baseline", "conservative"],
        serial_llm_calls=True,
        max_solver_workers=2,
        rag_top_k=2,
        enable_rag=True,
        max_test_rounds=1,
        generated_test_max_cases=40,
        sandbox_backend="process",
        data_dir=tmp_path / "data",
        outputs_dir=tmp_path / "outputs",
        db_path=tmp_path / "data" / "practice.db",
    )
    orchestrator = MultiAgentOrchestrator(settings, backend=FakeBackend())

    problem = PROJECT_ROOT / "examples" / "problems" / "two_sum.json"
    summary = orchestrator.run_problem(problem)

    assert summary.final_passed
    assert summary.final_pass_count == summary.total_tests
    assert summary.winner_solver_id == "solver-baseline"
    assert Path(summary.output_dir).exists()

    summary_file = Path(summary.output_dir) / "run_summary.json"
    payload = json.loads(summary_file.read_text(encoding="utf-8"))
    assert payload["winner_solver_id"] == "solver-baseline"
    assert len(payload["candidates"]) == 2
    assert payload["schema_version"] == "v1"
    assert "logs" in payload
    assert payload["logs"]["run_jsonl"] is not None

    candidate_rounds_path = Path(summary.output_dir) / "candidates" / "solver-baseline" / "test_rounds.json"
    rounds = json.loads(candidate_rounds_path.read_text(encoding="utf-8"))
    assert len(rounds) >= 1

    run_log_path = Path(summary.output_dir) / "logs" / "run.jsonl"
    assert run_log_path.exists()
    events = [
        json.loads(line)["event"]
        for line in run_log_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert "run.start" in events
    assert "run.end" in events


def test_orchestrator_rag_memory_retrieval(tmp_path: Path) -> None:
    settings = Settings(
        backend="openai",
        model="fake-qwen",
        api_key="ollama",
        base_url="http://localhost:11434/v1",
        solver_profiles=["baseline", "optimized"],
        serial_llm_calls=True,
        max_solver_workers=2,
        rag_top_k=2,
        enable_rag=True,
        max_test_rounds=1,
        generated_test_max_cases=30,
        sandbox_backend="process",
        data_dir=tmp_path / "data",
        outputs_dir=tmp_path / "outputs",
        db_path=tmp_path / "data" / "practice.db",
    )
    orchestrator = MultiAgentOrchestrator(settings, backend=FakeBackend())
    problem = PROJECT_ROOT / "examples" / "problems" / "binary_search.json"

    first = orchestrator.run_problem(problem)
    assert first.final_passed

    second = orchestrator.run_problem(problem)
    assert second.final_passed

    summary_file = Path(second.output_dir) / "run_summary.json"
    payload = json.loads(summary_file.read_text(encoding="utf-8"))
    assert len(payload["retrieved_memories"]) > 0


def test_serial_llm_default_enabled() -> None:
    settings = Settings()
    assert settings.serial_llm_calls is True
