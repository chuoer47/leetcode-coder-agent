from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from leetcode_multi_agent.model import (
    Problem,
    RunResult,
    TestCase as Case,
    TestCaseResult as CaseResult,
)
from mini_codex4lc.model import MiniCodexSettings, SingleAgentPolicy
from mini_codex4lc.runner import MiniCodexRunner
from tool_executor.model import ToolCallResult, ToolError, ToolRuntimeContext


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
        self.user_prompts: list[str] = []
        self.system_prompts: list[str] = []

    def set_event_logger(self, event_logger) -> None:
        self._event_logger = event_logger

    def chat_json(self, *args, **kwargs):
        self.metadatas.append(dict(kwargs.get("metadata") or {}))
        self.user_prompts.append(str(kwargs.get("user_prompt", "")))
        self.system_prompts.append(str(kwargs.get("system_prompt", "")))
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
        self.runtime_context = ToolRuntimeContext(metadata={})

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
            {"name": "run_solution_tests", "description": "legacy run tests", "readonly": False},
            {"name": "generate_duel_dataset", "description": "legacy duel dataset", "readonly": False},
            {"name": "run_duel", "description": "legacy duel run", "readonly": False},
            {"name": "workspace_write_solution", "description": "write solution", "readonly": False},
            {"name": "workspace_write_oracle", "description": "write oracle", "readonly": False},
            {"name": "workspace_write_gen_cases", "description": "write generator", "readonly": False},
            {"name": "workspace_read_solution", "description": "read solution", "readonly": True},
            {"name": "workspace_apply_unified_diff", "description": "apply diff", "readonly": False},
            {"name": "workspace_run_solution_tests", "description": "run tests", "readonly": False},
            {"name": "workspace_leetcode_run", "description": "leetcode local run", "readonly": False},
            {"name": "workspace_leetcode_submit", "description": "leetcode submit", "readonly": False},
            {"name": "workspace_generate_duel_dataset", "description": "duel dataset", "readonly": False},
            {"name": "workspace_run_duel", "description": "duel run", "readonly": False},
            {"name": "retrieve_memories", "description": "memory", "readonly": True},
            {"name": "template_retrieve", "description": "template scout", "readonly": True},
            {"name": "submit_solution", "description": "not allowed", "readonly": False},
        ]

    def _workspace_root(self) -> Path | None:
        run_root = str(self.runtime_context.metadata.get("run_root", "")).strip()
        if not run_root:
            return None
        path = Path(run_root) / "workspace"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _write_workspace_file(self, filename: str, content: str) -> None:
        ws = self._workspace_root()
        if ws is None:
            return
        (ws / filename).write_text(content, encoding="utf-8")

    def call(self, tool_name: str, arguments: dict[str, Any] | None = None, call_id: str = "") -> ToolCallResult:
        arguments = arguments or {}
        self.called_tools.append(tool_name)

        if tool_name == "workspace_write_solution":
            content = str(arguments.get("content", ""))
            self._write_workspace_file("solution.py", content)
            return ToolCallResult(
                tool_name=tool_name,
                call_id=call_id or "react-1",
                success=True,
                attempts=1,
                output={"filename": "solution.py", "bytes_written": len(content.encode("utf-8"))},
                routed_source="builtin",
                sandbox="process",
            )

        if tool_name == "workspace_write_oracle":
            content = str(arguments.get("content", ""))
            self._write_workspace_file("oracle.py", content)
            return ToolCallResult(
                tool_name=tool_name,
                call_id=call_id or "react-1",
                success=True,
                attempts=1,
                output={"filename": "oracle.py", "bytes_written": len(content.encode("utf-8"))},
                routed_source="builtin",
                sandbox="process",
            )

        if tool_name == "workspace_write_gen_cases":
            content = str(arguments.get("content", ""))
            self._write_workspace_file("gen_cases.py", content)
            return ToolCallResult(
                tool_name=tool_name,
                call_id=call_id or "react-1",
                success=True,
                attempts=1,
                output={"filename": "gen_cases.py", "bytes_written": len(content.encode("utf-8"))},
                routed_source="builtin",
                sandbox="process",
            )

        if tool_name == "workspace_run_solution_tests":
            if self.fail_run_tests:
                return ToolCallResult(
                    tool_name=tool_name,
                    call_id=call_id or "react-1",
                    success=False,
                    attempts=1,
                    error=ToolError(error_type="RuntimeError", message="tool failed", retryable=False),
                    routed_source="builtin",
                    sandbox="process",
                )
            return ToolCallResult(
                tool_name=tool_name,
                call_id=call_id or "react-1",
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

        if tool_name == "workspace_leetcode_run":
            return ToolCallResult(
                tool_name=tool_name,
                call_id=call_id or "react-1",
                success=True,
                attempts=1,
                output={
                    "mode": "leetcode_local_run",
                    "slug": "two-sum",
                    "function_name": "two_sum",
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

        if tool_name == "workspace_leetcode_submit":
            return ToolCallResult(
                tool_name=tool_name,
                call_id=call_id or "react-1",
                success=True,
                attempts=1,
                output={
                    "slug": "two-sum",
                    "submission_id": "123",
                    "finished": True,
                    "accepted": True,
                    "state": "SUCCESS",
                    "status_msg": "Accepted",
                    "status_runtime": "36 ms",
                    "status_memory": "16 MB",
                    "compare_result": "100.00%",
                    "poll_count": 1,
                    "poll_error_type": "",
                    "poll_error_message": "",
                    "diagnostics": {
                        "total_correct": 57,
                        "total_testcases": 57,
                        "last_testcase": "[2,7,11,15]\\n9",
                        "expected_output": "[0,1]",
                        "code_output": "[0,1]",
                    },
                    "artifact_path": "outputs/mini_codex4lc/two-sum/demo/online_submission_agent.json",
                },
                routed_source="builtin",
                sandbox="none",
            )

        if tool_name == "template_retrieve":
            _ = str(arguments.get("query", ""))
            return ToolCallResult(
                tool_name=tool_name,
                call_id=call_id or "react-1",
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

        if tool_name == "workspace_generate_duel_dataset":
            cases = [{"x": 1}, {"x": 2}, {"x": 3}]
            self._write_workspace_file("cases.json", json.dumps(cases, ensure_ascii=False, indent=2))
            return ToolCallResult(
                tool_name=tool_name,
                call_id=call_id or "react-1",
                success=True,
                attempts=1,
                output={
                    "cases": cases,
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

        if tool_name == "workspace_run_duel":
            return ToolCallResult(
                tool_name=tool_name,
                call_id=call_id or "react-1",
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
            call_id=call_id or "react-1",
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


class _FakeGatewayFinalCheckFailsOnce(_FakeGateway):
    def __init__(self, problem: Problem):
        super().__init__(problem=problem, fail_run_tests=False)
        self._final_check_calls = 0

    def call(self, tool_name: str, arguments: dict[str, Any] | None = None, call_id: str = "") -> ToolCallResult:
        if tool_name == "workspace_run_solution_tests":
            self._final_check_calls += 1
            if self._final_check_calls == 1:
                return ToolCallResult(
                    tool_name=tool_name,
                    call_id=call_id or "react-1",
                    success=True,
                    attempts=1,
                    output={
                        "total": 1,
                        "passed_count": 0,
                        "failed_count": 1,
                        "pass_ratio": 0.0,
                        "elapsed_ms": 0.6,
                        "runtime_error_type": "",
                        "runtime_error": "",
                        "results": [{"index": 0, "passed": False, "actual": [], "expected": [0, 1]}],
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


def test_runner_happy_path_writes_artifacts(tmp_path: Path) -> None:
    backend = _FakeBackend(
        responses=[
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "先检索模板。",
                "tool_name": "template_retrieve",
                "tool_arguments": {"query": "哈希表 两数之和"},
            },
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "写入候选代码。",
                "tool_name": "workspace_write_solution",
                "tool_arguments": {
                    "content": "def two_sum(nums, target):\n    seen = {}\n    for i, x in enumerate(nums):\n        if target - x in seen:\n            return [seen[target - x], i]\n        seen[x] = i\n    return []\n"
                },
                "approach": "哈希表",
                "time_complexity": "O(n)",
                "space_complexity": "O(n)",
            },
            {
                "schema_version": "v2",
                "action_type": "final_answer",
                "thought": "基础样例通过，结束。",
            },
        ]
    )
    gateway = _FakeGateway(problem=_problem(), fail_run_tests=False)

    runner = MiniCodexRunner(
        settings=_settings(tmp_path),
        backend=backend,
        tool_gateway=gateway,
        policy=SingleAgentPolicy(max_steps=8, max_tool_errors=3, enable_duel=False),
    )
    summary = runner.run_problem(Path("dummy.json"))

    assert summary.slug == "two-sum"
    assert summary.final_passed is True
    assert summary.tool_calls >= 2
    assert summary.tool_errors == 0

    output_dir = Path(summary.output_dir)
    assert (output_dir / "solution.py").exists()
    assert (output_dir / "react_trace.jsonl").exists()
    assert (output_dir / "react_trace.json").exists()
    assert (output_dir / "run_summary.json").exists()
    assert not (output_dir / "state_machine.json").exists()


def test_runner_fallback_workspace_solution_when_no_final_answer(tmp_path: Path) -> None:
    backend = _FakeBackend(
        responses=[
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "先写入候选代码。",
                "tool_name": "workspace_write_solution",
                "tool_arguments": {"content": "def two_sum(nums, target):\n    return []\n"},
            }
        ]
    )
    gateway = _FakeGateway(problem=_problem(), fail_run_tests=False)
    runner = MiniCodexRunner(
        settings=_settings(tmp_path),
        backend=backend,
        tool_gateway=gateway,
        policy=SingleAgentPolicy(max_steps=1, max_tool_errors=5, enable_duel=False),
    )
    summary = runner.run_problem(Path("dummy.json"))

    assert summary.stopped_reason == "fallback_workspace_solution"
    assert summary.tool_calls == 1


def test_runner_writes_unescaped_solution_when_final_code_escaped(tmp_path: Path) -> None:
    backend = _FakeBackend(
        responses=[
            {
                "schema_version": "v2",
                "action_type": "final_answer",
                "thought": "结束",
                "final_code": "def two_sum(nums, target):\\n    return []\\n",
            }
        ]
    )
    gateway = _FakeGateway(problem=_problem(), fail_run_tests=False)
    runner = MiniCodexRunner(
        settings=_settings(tmp_path),
        backend=backend,
        tool_gateway=gateway,
        policy=SingleAgentPolicy(max_steps=2, max_tool_errors=1, enable_duel=False),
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
                "action_type": "final_answer",
                "thought": "结束",
                "final_code": "def two_sum(nums, target):\n    return []\n",
            }
        ]
    )
    gateway = _FakeGateway(problem=_problem(), fail_run_tests=False)
    settings = _settings(tmp_path)
    settings.log_level = "DEBUG"
    runner = MiniCodexRunner(
        settings=settings,
        backend=backend,
        tool_gateway=gateway,
        policy=SingleAgentPolicy(max_steps=2, max_tool_errors=1, enable_duel=False),
    )
    _ = runner.run_problem(Path("dummy.json"))

    assert len(backend.metadatas) >= 1
    assert backend.metadatas[0].get("debug_tag") == "mini_codex4lc.debug.react-loop"


def test_runner_can_continue_after_final_answer_rejected(tmp_path: Path) -> None:
    backend = _FakeBackend(
        responses=[
            {
                "schema_version": "v2",
                "action_type": "final_answer",
                "thought": "先尝试结束（但会失败一次）。",
                "final_code": "def two_sum(nums, target):\n    return []\n",
            },
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "修复并写回代码。",
                "tool_name": "workspace_write_solution",
                "tool_arguments": {
                    "content": "def two_sum(nums, target):\n    seen = {}\n    for i, x in enumerate(nums):\n        if target - x in seen:\n            return [seen[target - x], i]\n        seen[x] = i\n    return []\n"
                },
            },
            {
                "schema_version": "v2",
                "action_type": "final_answer",
                "thought": "再次结束。",
            },
        ]
    )
    gateway = _FakeGatewayFinalCheckFailsOnce(problem=_problem())
    runner = MiniCodexRunner(
        settings=_settings(tmp_path),
        backend=backend,
        tool_gateway=gateway,
        policy=SingleAgentPolicy(max_steps=6, max_tool_errors=3, enable_duel=False),
    )
    summary = runner.run_problem(Path("dummy.json"))
    assert summary.final_passed is True
    assert summary.stopped_reason == "final_answer"


def test_runner_deduplicates_available_tools_by_canonical_name(tmp_path: Path) -> None:
    backend = _FakeBackend(
        responses=[
            {
                "schema_version": "v2",
                "action_type": "final_answer",
                "thought": "结束",
                "final_code": "def two_sum(nums, target):\n    return []\n",
            }
        ]
    )
    gateway = _FakeGateway(problem=_problem(), fail_run_tests=False)
    runner = MiniCodexRunner(
        settings=_settings(tmp_path),
        backend=backend,
        tool_gateway=gateway,
        policy=SingleAgentPolicy(max_steps=2, max_tool_errors=1, enable_duel=True),
    )
    _ = runner.run_problem(Path("dummy.json"))

    assert backend.user_prompts
    user_payload = json.loads(backend.user_prompts[0])
    assert "available_tools" not in user_payload

    assert backend.system_prompts
    system_prompt = backend.system_prompts[0]
    marker = "```json"
    assert marker in system_prompt
    json_start = system_prompt.index(marker) + len(marker)
    json_end = system_prompt.index("```", json_start)
    tool_catalog = json.loads(system_prompt[json_start:json_end].strip())
    tools = tool_catalog.get("available_tools", [])
    names = [str(item.get("name", "")) for item in tools if isinstance(item, dict)]
    assert names.count("workspace_run_solution_tests") == 1
    assert names.count("workspace_generate_duel_dataset") == 1
    assert names.count("workspace_run_duel") == 1


def test_runner_can_record_online_submission_summary(tmp_path: Path) -> None:
    backend = _FakeBackend(
        responses=[
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "先写入候选代码。",
                "tool_name": "workspace_write_solution",
                "tool_arguments": {
                    "content": "def two_sum(nums, target):\n    seen = {}\n    for i, x in enumerate(nums):\n        if target - x in seen:\n            return [seen[target - x], i]\n        seen[x] = i\n    return []\n"
                },
            },
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "先做本地运行确认。",
                "tool_name": "workspace_leetcode_run",
                "tool_arguments": {},
            },
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "在线提交并等待结果。",
                "tool_name": "workspace_leetcode_submit",
                "tool_arguments": {"wait": True, "max_polls": 1},
            },
            {
                "schema_version": "v2",
                "action_type": "final_answer",
                "thought": "在线通过，结束。",
            },
        ]
    )
    gateway = _FakeGateway(problem=_problem(), fail_run_tests=False)
    runner = MiniCodexRunner(
        settings=_settings(tmp_path),
        backend=backend,
        tool_gateway=gateway,
        policy=SingleAgentPolicy(max_steps=8, max_tool_errors=3, enable_duel=False),
    )
    summary = runner.run_problem(Path("dummy.json"), require_online_accept=True)
    assert summary.final_passed is True
    assert summary.online_attempted is True
    assert summary.online_accepted is True
    assert summary.online_submission_id == "123"
    assert summary.risk_metrics.get("submission_attempts") == 1

    run_summary_path = Path(summary.output_dir) / "run_summary.json"
    payload = json.loads(run_summary_path.read_text(encoding="utf-8"))
    ws = payload.get("working_state", {})
    online = ws.get("online_submission", {})
    assert online.get("accepted") is True
    assert online.get("submission_id") == "123"
    assert "compare_result" not in online
    assert online.get("hint") == "在线已通过，可准备结束。"


def test_runner_requires_online_accept_when_enabled(tmp_path: Path) -> None:
    backend = _FakeBackend(
        responses=[
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "先写入候选代码。",
                "tool_name": "workspace_write_solution",
                "tool_arguments": {"content": "def two_sum(nums, target):\n    return []\n"},
            },
            {
                "schema_version": "v2",
                "action_type": "final_answer",
                "thought": "本地通过，尝试结束。",
            },
            {
                "schema_version": "v2",
                "action_type": "final_answer",
                "thought": "继续尝试结束。",
            },
        ]
    )
    gateway = _FakeGateway(problem=_problem(), fail_run_tests=False)
    runner = MiniCodexRunner(
        settings=_settings(tmp_path),
        backend=backend,
        tool_gateway=gateway,
        policy=SingleAgentPolicy(max_steps=4, max_tool_errors=1, enable_duel=False),
    )
    summary = runner.run_problem(Path("dummy.json"), require_online_accept=True)
    assert summary.online_accepted is False
    assert summary.stopped_reason == "max_tool_errors_exceeded"


def test_runner_respects_external_tool_allowlist(tmp_path: Path) -> None:
    allowlist_path = tmp_path / "tool_allowlist.json"
    allowlist_path.write_text(
        json.dumps(
            {
                "schema_version": "v2",
                "default_profile": "limited",
                "profiles": {
                    "limited": {
                        "allowed_tools": [
                            "workspace_write_solution",
                            "workspace_run_solution_tests",
                        ]
                    }
                },
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    settings = _settings(tmp_path)
    settings.mini_codex4lc_tool_allowlist_profile = "limited"
    settings.mini_codex4lc_tool_allowlist_path = str(allowlist_path)

    backend = _FakeBackend(
        responses=[
            {
                "schema_version": "v2",
                "action_type": "tool_call",
                "thought": "尝试调用未放行工具。",
                "tool_name": "template_retrieve",
                "tool_arguments": {"query": "hash"},
            }
        ]
    )
    gateway = _FakeGateway(problem=_problem(), fail_run_tests=False)
    runner = MiniCodexRunner(
        settings=settings,
        backend=backend,
        tool_gateway=gateway,
        policy=SingleAgentPolicy(max_steps=1, max_tool_errors=2, enable_duel=False),
    )
    summary = runner.run_problem(Path("dummy.json"))
    assert summary.tool_errors == 1
    assert summary.risk_metrics.get("tool_not_allowed") == 1
