from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from leetcode_multi_agent.errors import LLMError
from leetcode_multi_agent.model import (
    Problem,
    RunResult,
    TestCase as Case,
    TestCaseResult as CaseResult,
)
from mini_codex4lc.model import MiniCodexSettings, SingleAgentPolicy
from mini_codex4lc.runner import MiniCodexRunner
from tool_executor.model import ToolCallResult, ToolError


class _FakeMemory:
    def __init__(self, payload: dict[str, Any]):
        self._payload = payload

    def to_prompt_payload(self) -> dict[str, Any]:
        return dict(self._payload)


class _FakeBackend:
    backend_name = "openai"

    def __init__(self, responses: list[Any], model: str = "qwen-local") -> None:
        self.responses = list(responses)
        self.model = model
        self._event_logger = None
        self.metadatas: list[dict[str, Any]] = []

    def set_event_logger(self, event_logger) -> None:
        self._event_logger = event_logger

    def chat_json(self, *args, **kwargs):
        self.metadatas.append(dict(kwargs.get("metadata") or {}))
        assert self.responses, "no fake response left"
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


class _FakeGateway:
    def __init__(self, problem: Problem, *, fail_run_tests: bool = False) -> None:
        self.problem = problem
        self.fail_run_tests = fail_run_tests
        self.called_tools: list[str] = []

    def set_event_logger(self, _event_logger) -> None:
        return None

    def load_problem(self, problem_path: Path | str) -> Problem:
        _ = problem_path
        return self.problem

    def retrieve_memories(self, query_text: str, top_k: int):
        assert query_text
        assert top_k > 0
        return [_FakeMemory({"memory_id": 1, "title": "哈希表", "score": 0.9})]

    def list_available_tools(self) -> list[dict[str, Any]]:
        return [
            {"name": "run_solution_tests", "description": "run tests", "readonly": False},
            {"name": "retrieve_memories", "description": "memory", "readonly": True},
            {"name": "template_retrieve", "description": "template scout", "readonly": True},
            {"name": "generate_duel_dataset", "description": "duel dataset", "readonly": False},
            {"name": "run_duel", "description": "duel run", "readonly": False},
            {"name": "submit_solution", "description": "not allowed", "readonly": False},
        ]

    def call(self, tool_name: str, arguments: dict[str, Any] | None = None, call_id: str = "") -> ToolCallResult:
        arguments = arguments or {}
        _ = call_id
        self.called_tools.append(tool_name)

        if tool_name == "run_solution_tests":
            if self.fail_run_tests:
                return ToolCallResult(
                    tool_name=tool_name,
                    call_id="react-1",
                    success=False,
                    attempts=1,
                    error=ToolError(error_type="RuntimeError", message="tool failed", retryable=False),
                    routed_source="builtin",
                    sandbox="process",
                )
            return ToolCallResult(
                tool_name=tool_name,
                call_id="react-1",
                success=True,
                attempts=1,
                output={
                    "total": 1,
                    "passed_count": 1,
                    "failed_count": 0,
                    "pass_ratio": 1.0,
                    "elapsed_ms": 1.2,
                    "runtime_error_type": "",
                    "runtime_error": "",
                    "results": [{"index": 0, "passed": True}],
                    "all_passed": True,
                },
                routed_source="builtin",
                sandbox="process",
            )

        if tool_name == "template_retrieve":
            _ = str(arguments.get("query", ""))
            return ToolCallResult(
                tool_name=tool_name,
                call_id="react-1",
                success=True,
                attempts=1,
                output={
                    "templates": [
                        "def prefix_sum(nums):\n    pre = [0]\n    for x in nums:\n        pre.append(pre[-1] + x)\n    return pre\n"
                    ],
                    "message": "模板类型：前缀和",
                },
                routed_source="builtin",
                sandbox="process",
            )

        if tool_name == "generate_duel_dataset":
            return ToolCallResult(
                tool_name=tool_name,
                call_id="react-1",
                success=True,
                attempts=1,
                output={
                    "cases": [{"x": 1}, {"x": 2}, {"x": 3}],
                    "seed": 42,
                    "source_count": 1,
                    "generated_count": 3,
                    "truncated": False,
                    "strategy": "duel_dataset_v1",
                    "categories": {"base": 1, "small_range": 1, "manual_extra": 1},
                    "artifact_path": "outputs/mini_codex4lc/two-sum/demo/duel/duel_dataset.json",
                    "artifact_format": "json",
                },
                routed_source="builtin",
                sandbox="process",
            )

        if tool_name == "run_duel":
            return ToolCallResult(
                tool_name=tool_name,
                call_id="react-1",
                success=True,
                attempts=1,
                output={
                    "total": 3,
                    "passed": 3,
                    "failed": 0,
                    "pass_ratio": 1.0,
                    "elapsed_ms": 1.0,
                    "all_passed": True,
                    "mismatch_total": 0,
                    "mismatches": [],
                    "runtime_error_type": "",
                    "runtime_error": "",
                },
                routed_source="builtin",
                sandbox="process",
            )

        return ToolCallResult(
            tool_name=tool_name,
            call_id="react-1",
            success=False,
            attempts=1,
            error=ToolError(error_type="RuntimeError", message="tool failed", retryable=False),
            routed_source="builtin",
            sandbox="process",
        )

    def run_solution(self, code: str, function_name: str, tests: list[Case], timeout_seconds: float) -> RunResult:
        assert "def two_sum" in code
        assert function_name == "two_sum"
        assert tests
        assert timeout_seconds > 0
        return RunResult(
            results=[
                CaseResult(
                    index=0,
                    passed=True,
                    input={"nums": [2, 7, 11, 15], "target": 9},
                    expected=[0, 1],
                    actual=[0, 1],
                    error="",
                )
            ],
            elapsed_ms=0.8,
        )


class _FakeGatewayWithFailedBaseTests(_FakeGateway):
    def call(self, tool_name: str, arguments: dict[str, Any] | None = None, call_id: str = "") -> ToolCallResult:
        _ = arguments, call_id
        self.called_tools.append(tool_name)
        if tool_name == "run_solution_tests":
            return ToolCallResult(
                tool_name=tool_name,
                call_id="react-1",
                success=True,
                attempts=1,
                output={
                    "total": 1,
                    "passed_count": 0,
                    "failed_count": 1,
                    "pass_ratio": 0.0,
                    "elapsed_ms": 1.1,
                    "runtime_error_type": "",
                    "runtime_error": "",
                    "results": [{"index": 0, "passed": False, "input": {"nums": [2, 7], "target": 9}, "expected": [0, 1], "actual": []}],
                    "all_passed": False,
                },
                routed_source="builtin",
                sandbox="process",
            )
        return super().call(tool_name=tool_name, arguments=arguments, call_id=call_id)


def _settings(tmp_path: Path) -> MiniCodexSettings:
    return MiniCodexSettings(
        backend="openai",
        model="qwen-local",
        api_key="ollama",
        base_url="http://localhost:11434/v1",
        data_dir=tmp_path / "data",
        outputs_dir=tmp_path / "outputs" / "mini_codex4lc",
        db_path=tmp_path / "data" / "practice.db",
        log_dir=tmp_path / "data" / "logs",
        log_db_path=tmp_path / "data" / "logs" / "events.db",
        log_sqlite_enabled=False,
    )


def _problem() -> Problem:
    return Problem(
        slug="two-sum",
        title="两数之和",
        description="给定整数数组和目标值，返回两个下标",
        function_name="two_sum",
        signature="def two_sum(nums, target):",
        constraints=["2 <= n <= 1e4"],
        tests=[Case(input={"nums": [2, 7, 11, 15], "target": 9}, expected=[0, 1], unordered=True)],
    )


def _happy_responses() -> list[dict[str, Any]]:
    return [
        {
            "schema_version": "v2",
            "action_type": "state_done",
            "thought": "题意已理解",
            "state_summary": "完成分析，进入实现",
            "next_state": "implement",
            "approach": "哈希表",
        },
        {
            "schema_version": "v2",
            "action_type": "tool_call",
            "thought": "检索可复用模板。",
            "tool_name": "template_retrieve",
            "tool_arguments": {"query": "哈希表 两数之和"},
        },
        {
            "schema_version": "v2",
            "action_type": "state_done",
            "thought": "实现完成",
            "state_summary": "代码可执行",
            "next_state": "base_test",
            "candidate_code": "def two_sum(nums, target):\n    seen = {}\n    for i, x in enumerate(nums):\n        if target - x in seen:\n            return [seen[target - x], i]\n        seen[x] = i\n    return []\n",
            "oracle_code": "def two_sum(nums, target):\n    for i in range(len(nums)):\n        for j in range(i + 1, len(nums)):\n            if nums[i] + nums[j] == target:\n                return [i, j]\n    return []\n",
            "time_complexity": "O(n)",
            "space_complexity": "O(n)",
        },
        {
            "schema_version": "v2",
            "action_type": "tool_call",
            "thought": "先跑基础测试",
            "tool_name": "run_solution_tests",
            "tool_arguments": {},
        },
        {
            "schema_version": "v2",
            "action_type": "state_done",
            "thought": "基础测试通过，进入对拍样例生成",
            "state_summary": "基础测试通过",
            "next_state": "duel_generate",
        },
        {
            "schema_version": "v2",
            "action_type": "tool_call",
            "thought": "生成对拍样例",
            "tool_name": "generate_duel_dataset",
            "tool_arguments": {"extra_inputs": [{"x": 0}]},
        },
        {
            "schema_version": "v2",
            "action_type": "state_done",
            "thought": "样例已生成，进入对拍执行",
            "state_summary": "对拍样例完成",
            "next_state": "duel_validate",
        },
        {
            "schema_version": "v2",
            "action_type": "tool_call",
            "thought": "执行对拍",
            "tool_name": "run_duel",
            "tool_arguments": {},
        },
        {
            "schema_version": "v2",
            "action_type": "state_done",
            "thought": "对拍通过，进入最终收敛",
            "state_summary": "对拍通过",
            "next_state": "finalize",
        },
        {
            "schema_version": "v2",
            "action_type": "final_answer",
            "thought": "给出最终答案",
            "final_code": "def two_sum(nums, target):\n    seen = {}\n    for i, x in enumerate(nums):\n        if target - x in seen:\n            return [seen[target - x], i]\n        seen[x] = i\n    return []\n",
            "approach": "哈希表",
            "time_complexity": "O(n)",
            "space_complexity": "O(n)",
        },
    ]


def test_runner_happy_path_writes_artifacts(tmp_path: Path) -> None:
    backend = _FakeBackend(responses=_happy_responses())
    gateway = _FakeGateway(problem=_problem(), fail_run_tests=False)

    runner = MiniCodexRunner(
        settings=_settings(tmp_path),
        backend=backend,
        tool_gateway=gateway,
        policy=SingleAgentPolicy(max_steps=16, max_tool_errors=3, state_max_turns=3),
    )
    summary = runner.run_problem(Path("dummy.json"))

    assert summary.slug == "two-sum"
    assert summary.final_passed is True
    assert summary.tool_calls >= 3
    assert summary.tool_errors == 0

    output_dir = Path(summary.output_dir)
    assert (output_dir / "solution.py").exists()
    assert (output_dir / "state_machine.json").exists()
    assert (output_dir / "react_trace.jsonl").exists()
    assert (output_dir / "run_summary.json").exists()
    assert not (output_dir / "plan.json").exists()


def test_runner_can_use_template_retrieve_during_implement(tmp_path: Path) -> None:
    backend = _FakeBackend(
        responses=[
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "先完成分析",
                "state_summary": "进入实现",
                "next_state": "implement",
            },
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "这题先检索可复用模板。",
                "tool_name": "template_retrieve",
                "tool_arguments": {"query": "哈希表 两数之和"},
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "模板已读，可以进入基础测试。",
                "state_summary": "代码骨架已明确。",
                "next_state": "base_test",
                "candidate_code": "def two_sum(nums, target):\n    seen = {}\n    for i, x in enumerate(nums):\n        if target - x in seen:\n            return [seen[target - x], i]\n        seen[x] = i\n    return []\n",
                "oracle_code": "def two_sum(nums, target):\n    for i in range(len(nums)):\n        for j in range(i + 1, len(nums)):\n            if nums[i] + nums[j] == target:\n                return [i, j]\n    return []\n",
            },
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "执行基础测试",
                "tool_name": "run_solution_tests",
                "tool_arguments": {},
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "基础测试通过",
                "state_summary": "进入 finalize",
                "next_state": "finalize",
            },
            {
                "schema_version": "v2",
                "action_type": "final_answer",
                "thought": "结束",
                "final_code": "def two_sum(nums, target):\n    seen = {}\n    for i, x in enumerate(nums):\n        if target - x in seen:\n            return [seen[target - x], i]\n        seen[x] = i\n    return []\n",
            },
        ]
    )
    gateway = _FakeGateway(problem=_problem(), fail_run_tests=False)
    runner = MiniCodexRunner(
        settings=_settings(tmp_path),
        backend=backend,
        tool_gateway=gateway,
        policy=SingleAgentPolicy(max_steps=10, max_tool_errors=2, state_max_turns=3, enable_duel=False),
    )

    summary = runner.run_problem(Path("dummy.json"))

    assert summary.final_passed is True
    assert gateway.called_tools[0] == "template_retrieve"
    assert "template_retrieve" in gateway.called_tools


def test_runner_fallback_candidate_code_when_no_final_answer(tmp_path: Path) -> None:
    backend = _FakeBackend(
        responses=[
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "分析完成",
                "state_summary": "进入实现",
                "next_state": "implement",
            },
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "先读模板导航",
                "tool_name": "template_retrieve",
                "tool_arguments": {"query": "哈希表 两数之和"},
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "实现完成",
                "state_summary": "进入测试",
                "next_state": "base_test",
                "candidate_code": "def two_sum(nums, target):\n    return []\n",
                "oracle_code": "def two_sum(nums, target):\n    for i in range(len(nums)):\n        for j in range(i+1, len(nums)):\n            if nums[i] + nums[j] == target:\n                return [i, j]\n    return []\n",
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "基础测试阶段完成",
                "state_summary": "测试失败，先收敛",
                "next_state": "finalize",
            },
        ]
    )
    gateway = _FakeGateway(problem=_problem(), fail_run_tests=False)

    runner = MiniCodexRunner(
        settings=_settings(tmp_path),
        backend=backend,
        tool_gateway=gateway,
        policy=SingleAgentPolicy(max_steps=4, max_tool_errors=5, state_max_turns=2),
    )
    summary = runner.run_problem(Path("dummy.json"))

    assert summary.stopped_reason == "fallback_candidate_code"
    assert summary.tool_calls == 1


def test_runner_writes_unescaped_solution_when_final_code_escaped(tmp_path: Path) -> None:
    backend = _FakeBackend(
        responses=[
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "分析完成",
                "state_summary": "进入实现",
                "next_state": "implement",
            },
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "先读模板导航",
                "tool_name": "template_retrieve",
                "tool_arguments": {"query": "哈希表 两数之和"},
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "实现完成，进入基础测试",
                "state_summary": "进入基础测试",
                "next_state": "base_test",
                "candidate_code": "def two_sum(nums, target):\n    return []\n",
            },
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "先执行基础测试",
                "tool_name": "run_solution_tests",
                "tool_arguments": {},
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "基础测试后收敛到最终阶段",
                "state_summary": "进入 finalize",
                "next_state": "finalize",
            },
            {
                "schema_version": "v2",
                "action_type": "final_answer",
                "thought": "结束",
                "final_code": "def two_sum(nums, target):\\n    return []\\n",
                "approach": "哈希表",
                "time_complexity": "O(n)",
                "space_complexity": "O(n)",
            },
        ]
    )
    gateway = _FakeGateway(problem=_problem(), fail_run_tests=False)
    runner = MiniCodexRunner(
        settings=_settings(tmp_path),
        backend=backend,
        tool_gateway=gateway,
        policy=SingleAgentPolicy(max_steps=7, max_tool_errors=1, state_max_turns=3, enable_duel=False),
    )
    summary = runner.run_problem(Path("dummy.json"))
    content = (Path(summary.output_dir) / "solution.py").read_text(encoding="utf-8")
    assert "def two_sum(nums, target):\n    return []" in content
    assert "\\n" not in content


def test_runner_debug_metadata_tagged_for_llm_calls(tmp_path: Path) -> None:
    backend = _FakeBackend(
        responses=[
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "分析完成",
                "state_summary": "进入实现",
                "next_state": "implement",
                "candidate_code": "def two_sum(nums, target):\n    return []\n",
            },
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "先读模板导航",
                "tool_name": "template_retrieve",
                "tool_arguments": {"query": "哈希表 两数之和"},
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "实现完成",
                "state_summary": "进入基础测试",
                "next_state": "base_test",
                "candidate_code": "def two_sum(nums, target):\n    return []\n",
            },
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "执行基础测试",
                "tool_name": "run_solution_tests",
                "tool_arguments": {},
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "基础测试后进入收尾",
                "state_summary": "进入 finalize",
                "next_state": "finalize",
            },
            {
                "schema_version": "v2",
                "action_type": "final_answer",
                "thought": "结束",
                "final_code": "def two_sum(nums, target):\n    return []\n",
                "approach": "哈希表",
                "time_complexity": "O(n)",
                "space_complexity": "O(n)",
            },
        ]
    )
    gateway = _FakeGateway(problem=_problem(), fail_run_tests=False)
    settings = _settings(tmp_path)
    settings.log_level = "DEBUG"
    runner = MiniCodexRunner(
        settings=settings,
        backend=backend,
        tool_gateway=gateway,
        policy=SingleAgentPolicy(max_steps=6, max_tool_errors=1, state_max_turns=3, enable_duel=False),
    )
    _ = runner.run_problem(Path("dummy.json"))

    assert len(backend.metadatas) >= 4
    assert backend.metadatas[0].get("debug_tag") == "mini_codex4lc.debug.state-react"
    assert backend.metadatas[1].get("debug_tag") == "mini_codex4lc.debug.state-react"


def test_runner_state_transition_is_constrained_and_falls_back(tmp_path: Path) -> None:
    backend = _FakeBackend(
        responses=[
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "分析完成",
                "state_summary": "进入实现",
                "next_state": "implement",
            },
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "先读模板导航",
                "tool_name": "template_retrieve",
                "tool_arguments": {"query": "哈希表 两数之和"},
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "实现完成",
                "state_summary": "进入基础测试",
                "next_state": "base_test",
                "candidate_code": "def two_sum(nums, target):\n    return []\n",
            },
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "先执行基础测试",
                "tool_name": "run_solution_tests",
                "tool_arguments": {},
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "尝试非法跳转",
                "state_summary": "直接跳 duel_validate",
                "next_state": "duel_validate",
            },
        ]
    )
    gateway = _FakeGateway(problem=_problem(), fail_run_tests=False)
    runner = MiniCodexRunner(
        settings=_settings(tmp_path),
        backend=backend,
        tool_gateway=gateway,
        policy=SingleAgentPolicy(max_steps=5, max_tool_errors=2, state_max_turns=3, enable_duel=False),
    )
    summary = runner.run_problem(Path("dummy.json"))
    assert summary.stopped_reason == "fallback_candidate_code"

    trace_path = Path(summary.output_dir) / "react_trace.json"
    trace_payload = json.loads(trace_path.read_text(encoding="utf-8"))
    fallback_rows = [row for row in trace_payload if row.get("action_type") == "state_done" and row.get("metadata", {}).get("transition_fallback_used")]
    assert fallback_rows, "应存在非法迁移回退记录"


def test_runner_handles_state_name_action_type_and_continues(tmp_path: Path) -> None:
    backend = _FakeBackend(
        responses=[
            {
                "schema_version": "v2",
                "action_type": "implement",
                "thought": "错误 action_type",
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "分析完成",
                "state_summary": "进入实现",
                "next_state": "implement",
            },
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "先读模板导航",
                "tool_name": "template_retrieve",
                "tool_arguments": {"query": "哈希表 两数之和"},
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "实现完成",
                "state_summary": "进入基础测试",
                "next_state": "base_test",
                "candidate_code": "def two_sum(nums, target):\n    return []\n",
            },
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "执行基础测试",
                "tool_name": "run_solution_tests",
                "tool_arguments": {},
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "基础测试后收敛",
                "state_summary": "进入 finalize",
                "next_state": "finalize",
            },
            {
                "schema_version": "v2",
                "action_type": "final_answer",
                "thought": "给出最终答案",
                "final_code": "def two_sum(nums, target):\n    return []\n",
            },
        ]
    )
    gateway = _FakeGateway(problem=_problem(), fail_run_tests=False)
    runner = MiniCodexRunner(
        settings=_settings(tmp_path),
        backend=backend,
        tool_gateway=gateway,
        policy=SingleAgentPolicy(max_steps=9, max_tool_errors=2, state_max_turns=3, enable_duel=False),
    )
    summary = runner.run_problem(Path("dummy.json"))

    assert summary.tool_errors == 1
    trace = json.loads((Path(summary.output_dir) / "react_trace.json").read_text(encoding="utf-8"))
    assert any(item.get("metadata", {}).get("error_type") == "MissingCandidateCode" for item in trace)
    assert not any(item.get("action_type") == "protocol_error" for item in trace)


def test_runner_requires_candidate_code_when_implement_done(tmp_path: Path) -> None:
    backend = _FakeBackend(
        responses=[
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "分析完成",
                "state_summary": "进入实现",
                "next_state": "implement",
            },
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "先读模板导航",
                "tool_name": "template_retrieve",
                "tool_arguments": {"query": "哈希表 两数之和"},
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "错误：未提供 candidate_code",
                "state_summary": "进入基础测试",
                "next_state": "base_test",
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "补齐代码",
                "state_summary": "进入基础测试",
                "next_state": "base_test",
                "candidate_code": "def two_sum(nums, target):\n    return []\n",
            },
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "执行基础测试",
                "tool_name": "run_solution_tests",
                "tool_arguments": {},
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "收敛",
                "state_summary": "进入 finalize",
                "next_state": "finalize",
            },
            {
                "schema_version": "v2",
                "action_type": "final_answer",
                "thought": "结束",
                "final_code": "def two_sum(nums, target):\n    return []\n",
            },
        ]
    )
    gateway = _FakeGateway(problem=_problem(), fail_run_tests=False)
    runner = MiniCodexRunner(
        settings=_settings(tmp_path),
        backend=backend,
        tool_gateway=gateway,
        policy=SingleAgentPolicy(max_steps=10, max_tool_errors=3, state_max_turns=4, enable_duel=False),
    )
    summary = runner.run_problem(Path("dummy.json"))
    assert summary.tool_errors == 1
    trace = json.loads((Path(summary.output_dir) / "react_trace.json").read_text(encoding="utf-8"))
    assert any(item.get("metadata", {}).get("error_type") == "MissingCandidateCode" for item in trace)


def test_runner_treats_llm_json_parse_error_as_protocol_error_and_continues(tmp_path: Path) -> None:
    backend = _FakeBackend(
        responses=[
            LLMError("Failed to parse model JSON output: {broken"),
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "分析完成",
                "state_summary": "进入实现",
                "next_state": "implement",
            },
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "检索模板",
                "tool_name": "template_retrieve",
                "tool_arguments": {"query": "哈希表 两数之和"},
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "实现完成",
                "state_summary": "进入基础测试",
                "next_state": "base_test",
                "candidate_code": "def two_sum(nums, target):\n    seen = {}\n    for i, x in enumerate(nums):\n        if target - x in seen:\n            return [seen[target - x], i]\n        seen[x] = i\n    return []\n",
            },
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "执行基础测试",
                "tool_name": "run_solution_tests",
                "tool_arguments": {},
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "进入收尾",
                "state_summary": "进入 finalize",
                "next_state": "finalize",
            },
            {
                "schema_version": "v2",
                "action_type": "final_answer",
                "thought": "给出最终答案",
                "final_code": "def two_sum(nums, target):\n    seen = {}\n    for i, x in enumerate(nums):\n        if target - x in seen:\n            return [seen[target - x], i]\n        seen[x] = i\n    return []\n",
            },
        ]
    )
    gateway = _FakeGateway(problem=_problem(), fail_run_tests=False)
    runner = MiniCodexRunner(
        settings=_settings(tmp_path),
        backend=backend,
        tool_gateway=gateway,
        policy=SingleAgentPolicy(max_steps=10, max_tool_errors=3, state_max_turns=3, enable_duel=False),
    )
    summary = runner.run_problem(Path("dummy.json"))

    assert summary.final_passed is True
    assert summary.tool_errors == 1
    trace = json.loads((Path(summary.output_dir) / "react_trace.json").read_text(encoding="utf-8"))
    assert any(item.get("action_type") == "protocol_error" for item in trace)


def test_runner_requires_fresh_base_test_before_base_state_done(tmp_path: Path) -> None:
    backend = _FakeBackend(
        responses=[
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "分析完成",
                "state_summary": "进入实现",
                "next_state": "implement",
            },
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "先读模板导航",
                "tool_name": "template_retrieve",
                "tool_arguments": {"query": "哈希表 两数之和"},
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "实现 v1",
                "state_summary": "进入基础测试",
                "next_state": "base_test",
                "candidate_code": "def two_sum(nums, target):\n    return []\n",
            },
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "执行基础测试 v1",
                "tool_name": "run_solution_tests",
                "tool_arguments": {},
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "进入修复",
                "state_summary": "测试失败，进入实现",
                "next_state": "implement",
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "实现 v2",
                "state_summary": "进入基础测试",
                "next_state": "base_test",
                "candidate_code": "def two_sum(nums, target):\n    if len(nums) >= 2:\n        return [0, 1]\n    return []\n",
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "错误：未重新测试",
                "state_summary": "直接进入 finalize",
                "next_state": "finalize",
            },
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "补跑基础测试 v2",
                "tool_name": "run_solution_tests",
                "tool_arguments": {},
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "收敛",
                "state_summary": "进入 finalize",
                "next_state": "finalize",
            },
            {
                "schema_version": "v2",
                "action_type": "final_answer",
                "thought": "结束",
                "final_code": "def two_sum(nums, target):\n    if len(nums) >= 2:\n        return [0, 1]\n    return []\n",
            },
        ]
    )
    gateway = _FakeGatewayWithFailedBaseTests(problem=_problem(), fail_run_tests=False)
    runner = MiniCodexRunner(
        settings=_settings(tmp_path),
        backend=backend,
        tool_gateway=gateway,
        policy=SingleAgentPolicy(max_steps=12, max_tool_errors=3, state_max_turns=4, enable_duel=False),
    )
    summary = runner.run_problem(Path("dummy.json"))
    assert summary.tool_errors == 1
    trace = json.loads((Path(summary.output_dir) / "react_trace.json").read_text(encoding="utf-8"))
    assert any(item.get("metadata", {}).get("error_type") == "StaleBaseRun" for item in trace)


def test_runner_fallback_placeholder_code_when_no_candidate(tmp_path: Path) -> None:
    backend = _FakeBackend(
        responses=[
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "分析完成",
                "state_summary": "进入实现",
                "next_state": "implement",
            },
            {
                "schema_version": "v2",
                "action_type": "state_done",
                "thought": "实现失败，未产出代码",
                "state_summary": "仍在实现",
                "next_state": "base_test",
            },
        ]
    )
    gateway = _FakeGateway(problem=_problem(), fail_run_tests=False)
    runner = MiniCodexRunner(
        settings=_settings(tmp_path),
        backend=backend,
        tool_gateway=gateway,
        policy=SingleAgentPolicy(max_steps=2, max_tool_errors=5, state_max_turns=2, enable_duel=False),
    )
    summary = runner.run_problem(Path("dummy.json"))

    assert summary.stopped_reason == "fallback_placeholder_code"
    content = (Path(summary.output_dir) / "solution.py").read_text(encoding="utf-8")
    assert "NotImplementedError" in content
