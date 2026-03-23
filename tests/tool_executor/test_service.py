from __future__ import annotations

from pathlib import Path

from leetcode_multi_agent.model import RunRecord, ScoreCard, Settings, VoteResult
from leetcode_multi_agent.storage import SQLiteStorage
from tool_executor.model import ToolRuntimeContext
from tool_executor.service import ToolExecutionService


def _settings(tmp_path: Path) -> Settings:
    return Settings(
        sandbox_backend="process",
        data_dir=tmp_path / "data",
        outputs_dir=tmp_path / "outputs",
        db_path=tmp_path / "data" / "practice.db",
        leetcode_cookie="csrftoken=fake; session=demo",
        leetcode_csrf_token="fake",
    )


def test_service_can_invoke_default_registered_tool(tmp_path: Path) -> None:
    service = ToolExecutionService.from_config()

    problem_path = tmp_path / "p.json"
    problem_path.write_text(
        '{"slug":"x","title":"X","description":"d","function_name":"f","signature":"def f():","tests":[]}',
        encoding="utf-8",
    )

    result = service.invoke(
        tool_name="load_problem",
        arguments={"problem_path": str(problem_path)},
        context=ToolRuntimeContext(),
    )
    assert result.success is True
    assert result.output["slug"] == "x"


def test_service_approval_required_tool_denied_by_default() -> None:
    service = ToolExecutionService.from_config()
    result = service.invoke(
        tool_name="shell_write_file",
        arguments={"path": "tmp.txt", "content": "x"},
        context=ToolRuntimeContext(),
    )
    assert result.success is False
    assert result.error is not None
    assert result.error.error_type == "ApprovalDenied"


def test_service_run_solution_wrapper(tmp_path: Path) -> None:
    service = ToolExecutionService.from_config(settings=_settings(tmp_path))
    result = service.run_solution(
        code="def add(a: int, b: int) -> int:\n    return a + b\n",
        function_name="add",
        tests=[{"input": {"a": 1, "b": 2}, "expected": 3}],
    )
    assert result.total == 1
    assert result.passed_count == 1


def test_service_duel_wrappers(tmp_path: Path) -> None:
    service = ToolExecutionService.from_config(settings=_settings(tmp_path))
    generated = service.generate_duel_cases(
        base_tests=[
            {"input": {"x": 1}, "expected": 2},
            {"input": {"x": 2}, "expected": 3},
        ],
        max_cases=5,
        mutations_per_case=2,
        seed=5,
    )
    assert generated["seed"] == 5
    assert generated["generated_count"] <= 5

    artifact = tmp_path / "duel" / "dataset.json"
    dataset = service.generate_duel_dataset(
        base_tests=[
            {"input": {"points": [[1, 1], [1, 2], [2, 2]]}, "expected": 4},
        ],
        max_cases=12,
        max_small_cases=6,
        max_extreme_cases=4,
        seed=19,
        output_path=artifact,
        extra_inputs=[{"points": [[0, 0]]}],
    )
    assert dataset["seed"] == 19
    assert dataset["artifact_path"] == str(artifact)
    assert artifact.exists()

    duel = service.run_duel(
        candidate_code="def solve(x: int) -> int:\n    return x * 2\n",
        oracle_code="def solve(x: int) -> int:\n    return x + x\n",
        function_name="solve",
        cases=generated["cases"],
        timeout_seconds=2.0,
        top_k=2,
    )
    assert duel["runtime_error_type"] == ""
    assert duel["all_passed"] is True


def test_service_storage_wrappers(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    storage = SQLiteStorage(settings.db_path)
    storage.add_memory(
        slug="two-sum",
        title="两数之和",
        keywords=["hash", "sum"],
        template_card="哈希模板",
        reflection="注意重复元素",
        mistake_patterns=["漏判"],
        trigger_signals=["两数求和"],
        code_snippet="def two_sum(...): pass",
    )
    storage.record_run(
        RunRecord(
            run_id="run_1",
            slug="two-sum",
            title="两数之和",
            backend="openai",
            model="qwen",
            solver_passed=True,
            final_passed=True,
            solver_pass_count=3,
            final_pass_count=3,
            total_tests=3,
            output_dir="outputs/two-sum/run_1",
        )
    )
    storage.record_scorecard(
        run_id="run_1",
        slug="two-sum",
        solver_id="solver-baseline",
        is_winner=True,
        scorecard=ScoreCard(correctness=90, efficiency=91, robustness=92, readability=93, total=91.5),
        vote=VoteResult(
            correctness_score=90,
            complexity_score=90,
            reviewer_risk_score=90,
            concise_score=90,
            stability_score=90,
            total_score=90,
            tie_break_pass_count=3,
            tie_break_efficiency=90,
            tie_break_code_len=120,
        ),
        pass_count=3,
        total_tests=3,
    )

    service = ToolExecutionService.from_config(settings=settings)
    memories = service.retrieve_memories("two sum", top_k=1)
    runs = service.list_runs(limit=1)
    trend = service.score_trend(limit=1)

    assert len(memories) == 1
    assert len(runs) == 1
    assert len(trend) == 1


def test_service_shell_wrappers(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    service = ToolExecutionService.from_config(settings=settings)
    workspace = tmp_path / "workspace"
    workspace.mkdir(parents=True, exist_ok=True)
    (workspace / "hello.txt").write_text("hello", encoding="utf-8")

    listed = service.shell_list_directory(path=".", workspace_root=workspace)
    read = service.shell_read_file(path="hello.txt", workspace_root=workspace)
    searched = service.shell_search_text(query="hello", glob="*.txt", workspace_root=workspace)
    written = service.shell_write_file(
        path="out.txt",
        content="done",
        workspace_root=workspace,
        context=ToolRuntimeContext(settings=settings, approved_tools={"shell_write_file"}),
    )
    env_info = service.shell_environment_info(env_keys=["HOME"], workspace_root=workspace)

    assert listed["entries_count"] >= 1
    assert "hello" in read["content"]
    assert searched["match_count"] == 1
    assert written["bytes_written"] == 4
    assert "python_version" in env_info["outputs"]


def test_service_serp_search_wrapper(monkeypatch, tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    service = ToolExecutionService.from_config(settings=settings)
    called: list[tuple[str, dict]] = []

    def fake_invoke_or_raise(tool_name, arguments=None, context=None, call_id=""):
        _ = (context, call_id)
        called.append((str(tool_name), dict(arguments or {})))
        if tool_name == "serp_search":
            return {"provider": "serpapi", "query": arguments["query"], "items": [], "total": 0}
        raise AssertionError(f"unexpected tool: {tool_name}")

    monkeypatch.setattr(service, "invoke_or_raise", fake_invoke_or_raise)

    payload = service.serp_search("two sum", top_k=3, timeout_seconds=5.0)
    assert payload["provider"] == "serpapi"
    assert payload["query"] == "two sum"
    assert called == [("serp_search", {"query": "two sum", "top_k": 3, "timeout_seconds": 5.0})]


def test_service_workspace_leetcode_wrappers(monkeypatch, tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    service = ToolExecutionService.from_config(settings=settings)
    called: list[tuple[str, dict]] = []

    def fake_invoke_or_raise(tool_name, arguments=None, context=None, call_id=""):
        _ = (context, call_id)
        called.append((str(tool_name), dict(arguments or {})))
        if tool_name == "workspace_leetcode_run":
            return {"all_passed": True, "passed_count": 1}
        if tool_name == "workspace_leetcode_submit":
            return {"submission_id": "123", "accepted": True}
        raise AssertionError(f"unexpected tool: {tool_name}")

    monkeypatch.setattr(service, "invoke_or_raise", fake_invoke_or_raise)

    run_payload = service.workspace_leetcode_run(
        function_name="two_sum",
        tests=[{"input": {"nums": [2, 7], "target": 9}, "expected": [0, 1], "unordered": True}],
        timeout_seconds=2.0,
    )
    submit_payload = service.workspace_leetcode_submit(
        slug="two-sum",
        function_name="two_sum",
        wait=False,
        poll_interval_seconds=0.5,
        max_polls=1,
        timeout_seconds=8.0,
    )

    assert run_payload["all_passed"] is True
    assert submit_payload["submission_id"] == "123"
    assert [item[0] for item in called] == ["workspace_leetcode_run", "workspace_leetcode_submit"]
