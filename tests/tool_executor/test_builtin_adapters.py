from __future__ import annotations

import json
from pathlib import Path

from execution.workspace_tools.layout import RunWorkspace
from leetcode_core.model import LeetCodeCacheResult, PreparedSubmission
from leetcode_multi_agent.model import RunRecord, ScoreCard, Settings, VoteResult
from leetcode_multi_agent.storage import SQLiteStorage
from tool_executor import adapters
from tool_executor.model import ToolRuntimeContext


def _settings(tmp_path: Path) -> Settings:
    return Settings(
        sandbox_backend="process",
        data_dir=tmp_path / "data",
        outputs_dir=tmp_path / "outputs",
        db_path=tmp_path / "data" / "practice.db",
        leetcode_cookie="csrftoken=fake; session=demo",
        leetcode_csrf_token="fake",
    )


def test_load_problem_adapter(tmp_path: Path) -> None:
    problem_path = tmp_path / "two_sum.json"
    problem_path.write_text(
        json.dumps(
            {
                "schema_version": "v1",
                "slug": "two-sum",
                "title": "两数之和",
                "description": "desc",
                "function_name": "two_sum",
                "signature": "def two_sum(nums: list[int], target: int) -> list[int]:",
                "constraints": [],
                "tests": [
                    {"input": {"nums": [2, 7, 11, 15], "target": 9}, "expected": [0, 1], "unordered": True}
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    result = adapters.load_problem({"problem_path": str(problem_path)}, ToolRuntimeContext())
    assert result["slug"] == "two-sum"
    assert result["function_name"] == "two_sum"


def test_run_solution_tests_adapter(tmp_path: Path) -> None:
    context = ToolRuntimeContext(settings=_settings(tmp_path), allow_mutation=True)
    result = adapters.run_solution_tests(
        {
            "code": "def add(a: int, b: int) -> int:\n    return a + b\n",
            "function_name": "add",
            "tests": [{"input": {"a": 1, "b": 2}, "expected": 3}],
            "timeout_seconds": 1.0,
        },
        context,
    )
    assert result["all_passed"] is True
    assert result["passed_count"] == 1


def test_run_test_generator_adapter(tmp_path: Path) -> None:
    context = ToolRuntimeContext(settings=_settings(tmp_path), allow_mutation=True)
    script_path = tmp_path / "gen.py"
    script_path.write_text(
        "import json\nprint(json.dumps([{'input': {'x': 1}, 'expected': 2}], ensure_ascii=False))\n",
        encoding="utf-8",
    )

    result = adapters.run_test_generator(
        {
            "script_path": str(script_path),
            "timeout_seconds": 1.0,
        },
        context,
    )
    assert result["error"] is None
    assert len(result["tests"]) == 1


def test_generate_duel_cases_adapter(tmp_path: Path) -> None:
    context = ToolRuntimeContext(settings=_settings(tmp_path), allow_mutation=True)
    result = adapters.generate_duel_cases(
        {
            "base_tests": [
                {"input": {"x": 1}, "expected": 2},
                {"input": {"x": 2}, "expected": 3},
            ],
            "max_cases": 6,
            "mutations_per_case": 2,
            "seed": 11,
        },
        context,
    )
    assert result["seed"] == 11
    assert result["generated_count"] <= 6
    assert len(result["cases"]) == result["generated_count"]


def test_generate_duel_dataset_adapter_writes_artifact(tmp_path: Path) -> None:
    context = ToolRuntimeContext(settings=_settings(tmp_path), allow_mutation=True)
    artifact = tmp_path / "duel" / "duel_dataset.json"
    result = adapters.generate_duel_dataset(
        {
            "base_tests": [
                {"input": {"points": [[1, 1], [1, 2], [2, 2]]}, "expected": 4},
            ],
            "max_cases": 10,
            "max_small_cases": 6,
            "max_extreme_cases": 4,
            "seed": 17,
            "output_path": str(artifact),
            "extra_inputs": [
                {"points": [[0, 0]]},
                {"points": [[0, 0], [0, 1], [1, 1], [2, 1], [2, 2]]},
            ],
        },
        context,
    )
    assert result["seed"] == 17
    assert result["generated_count"] >= 3
    assert result["artifact_path"] == str(artifact)
    assert artifact.exists()
    payload = json.loads(artifact.read_text(encoding="utf-8"))
    assert payload["schema_version"] == "v2"
    assert payload["categories"]["small_range"] >= 1


def test_run_duel_adapter(tmp_path: Path) -> None:
    context = ToolRuntimeContext(settings=_settings(tmp_path), allow_mutation=True)
    result = adapters.run_duel(
        {
            "candidate_code": "def solve(x: int) -> int:\n    return x * 2\n",
            "oracle_code": "def solve(x: int) -> int:\n    return x + x\n",
            "function_name": "solve",
            "cases": [{"x": 1}, {"x": 3}, {"x": 5}],
            "timeout_seconds": 2.0,
            "top_k": 2,
        },
        context,
    )
    assert result["runtime_error_type"] == ""
    assert result["mismatch_total"] == 0
    assert result["all_passed"] is True


def test_workspace_leetcode_run_adapter(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    run_root = tmp_path / "outputs" / "two-sum" / "demo-run"
    run_root.mkdir(parents=True, exist_ok=True)
    workspace = RunWorkspace.from_run_root(run_root)
    workspace.ensure_layout()
    workspace.resolve_workspace_file("solution.py").write_text(
        "def two_sum(nums, target):\n"
        "    seen = {}\n"
        "    for i, x in enumerate(nums):\n"
        "        y = target - x\n"
        "        if y in seen:\n"
        "            return [seen[y], i]\n"
        "        seen[x] = i\n"
        "    return []\n",
        encoding="utf-8",
    )

    context = ToolRuntimeContext(
        settings=settings,
        allow_mutation=True,
        metadata={
            "run_root": str(run_root),
            "problem_slug": "two-sum",
            "problem_function_name": "two_sum",
            "problem_tests": [
                {"input": {"nums": [2, 7, 11, 15], "target": 9}, "expected": [0, 1], "unordered": True},
            ],
        },
    )

    result = adapters.workspace_leetcode_run({"timeout_seconds": 2.0}, context)
    assert result["mode"] == "leetcode_local_run"
    assert result["slug"] == "two-sum"
    assert result["function_name"] == "two_sum"
    assert result["all_passed"] is True
    assert result["passed_count"] == 1


def test_workspace_leetcode_submit_adapter(monkeypatch, tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    run_root = tmp_path / "outputs" / "two-sum" / "demo-run"
    run_root.mkdir(parents=True, exist_ok=True)
    workspace = RunWorkspace.from_run_root(run_root)
    workspace.ensure_layout()
    workspace.resolve_workspace_file("solution.py").write_text(
        "def two_sum(nums, target):\n"
        "    seen = {}\n"
        "    for i, x in enumerate(nums):\n"
        "        y = target - x\n"
        "        if y in seen:\n"
        "            return [seen[y], i]\n"
        "        seen[x] = i\n"
        "    return []\n",
        encoding="utf-8",
    )

    context = ToolRuntimeContext(
        settings=settings,
        allow_mutation=True,
        metadata={
            "run_root": str(run_root),
            "problem_slug": "two-sum",
            "problem_function_name": "two_sum",
        },
    )

    def fake_fetch_question(*_args, **_kwargs):
        return {
            "questionId": "1",
            "metaData": json.dumps({"name": "twoSum"}, ensure_ascii=False),
        }

    def fake_submit(*_args, **_kwargs):
        return {"submission_id": "123", "state": "PENDING"}

    def fake_check(*_args, **_kwargs):
        return {
            "submission_id": "123",
            "finished": True,
            "state": "SUCCESS",
            "status_msg": "Accepted",
            "status_runtime": "36 ms",
            "status_memory": "16 MB",
            "compare_result": "100.00%",
            "raw_response": {
                "last_testcase": "[2,7,11,15]\\n9",
                "expected_output": "[0,1]",
                "code_output": "[0,1]",
                "total_correct": 57,
                "total_testcases": 57,
            },
        }

    monkeypatch.setattr(adapters, "fetch_leetcode_cn_question", fake_fetch_question)
    monkeypatch.setattr(adapters, "submit_leetcode_cn_solution", fake_submit)
    monkeypatch.setattr(adapters, "check_leetcode_cn_submission", fake_check)

    result = adapters.workspace_leetcode_submit(
        {
            "wait": True,
            "max_polls": 2,
            "poll_interval_seconds": 0.01,
            "timeout_seconds": 5.0,
        },
        context,
    )
    assert result["slug"] == "two-sum"
    assert result["submission_id"] == "123"
    assert result["finished"] is True
    assert result["accepted"] is True
    assert result["status_msg"] == "Accepted"
    assert result["function_name"] == "twoSum"
    assert result["poll_count"] == 1
    artifact = Path(result["artifact_path"])
    assert artifact.exists()
    payload = json.loads(artifact.read_text(encoding="utf-8"))
    assert payload["submission_id"] == "123"


def test_storage_adapters(tmp_path: Path) -> None:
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

    context = ToolRuntimeContext(settings=settings)
    memories = adapters.retrieve_memories({"query_text": "two sum", "top_k": 1}, context)
    runs = adapters.list_runs({"limit": 1}, context)
    trend = adapters.score_trend({"limit": 1}, context)

    assert memories["count"] == 1
    assert runs["count"] == 1
    assert trend["count"] == 1


def test_serp_search_adapter(monkeypatch, tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    settings.serpapi_api_key = "fake-key"
    settings.serpapi_max_results = 4
    context = ToolRuntimeContext(settings=settings)

    captured: dict[str, object] = {}

    def fake_search_serpapi(**kwargs):
        captured.update(kwargs)
        return {
            "schema_version": "v1",
            "provider": "serpapi",
            "query": kwargs["query"],
            "engine": kwargs["engine"],
            "top_k": kwargs["top_k"],
            "items": [
                {
                    "title": "LeetCode Two Sum",
                    "url": "https://leetcode.cn/problems/two-sum/",
                    "snippet": "hash map",
                    "source": "leetcode.cn",
                    "position": 1,
                    "date": "",
                }
            ],
            "total": 1,
            "elapsed_ms": 12.5,
            "from_cache": False,
        }

    monkeypatch.setattr(adapters, "search_serpapi", fake_search_serpapi)

    result = adapters.serp_search(
        {
            "query": "two sum hash map",
            "top_k": 99,
        },
        context,
    )

    assert result["provider"] == "serpapi"
    assert result["total"] == 1
    assert captured["query"] == "two sum hash map"
    assert captured["top_k"] == 4
    assert str(captured["cache_dir"]).endswith("serpapi_cache")


def test_fetch_prepare_submit_status_adapters(monkeypatch, tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    context = ToolRuntimeContext(settings=settings, allow_mutation=True)

    def fake_fetch(*_args, **_kwargs):
        return LeetCodeCacheResult(
            slug="two-sum",
            title="两数之和",
            tests_count=3,
            raw_path=tmp_path / "raw.json",
            normalized_path=tmp_path / "normalized.json",
            cache_hit=False,
        )

    def fake_prepare(*_args, **_kwargs):
        return PreparedSubmission(
            schema_version="v1",
            slug="two-sum",
            title="两数之和",
            question_id="1",
            function_name="twoSum",
            lang="python3",
            output_dir=str(tmp_path / "outputs"),
            source_solution_path=str(tmp_path / "solution.py"),
            source_summary_path=str(tmp_path / "run_summary.json"),
            typed_code="class Solution:\n    pass\n",
            typed_code_preview="class Solution:\n    pass\n",
            confirm_token="token",
            submit_endpoint="https://leetcode.cn/problems/two-sum/submit/",
            status_endpoint_template="https://leetcode.cn/submissions/detail/{submission_id}/check/",
        )

    def fake_submit(*_args, **_kwargs):
        return {"submission_id": "123", "state": "PENDING"}

    def fake_status(*_args, **_kwargs):
        return {"submission_id": "123", "state": "SUCCESS"}

    monkeypatch.setattr(adapters, "fetch_normalize_and_cache", fake_fetch)
    monkeypatch.setattr(adapters, "prepare_submission_from_output", fake_prepare)
    monkeypatch.setattr(adapters, "submit_leetcode_cn_solution", fake_submit)
    monkeypatch.setattr(adapters, "check_leetcode_cn_submission", fake_status)

    fetched = adapters.fetch_leetcode_problem({"url_or_slug": "two-sum"}, context)
    prepared = adapters.prepare_submission({"output_dir": str(tmp_path / "outputs")}, context)
    submitted = adapters.submit_solution(
        {
            "confirm": True,
            "slug": "two-sum",
            "question_id": "1",
            "typed_code": "class Solution: pass",
        },
        context,
    )
    status = adapters.check_submission_status({"slug": "two-sum", "submission_id": "123"}, context)

    assert fetched["slug"] == "two-sum"
    assert prepared["confirm_token"] == "token"
    assert submitted["submission_id"] == "123"
    assert status["state"] == "SUCCESS"


def test_shell_adapters(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    context = ToolRuntimeContext(settings=settings, allow_mutation=True)

    workspace = tmp_path / "workspace"
    workspace.mkdir(parents=True, exist_ok=True)
    source = workspace / "a.txt"
    source.write_text("hello\nworld\n", encoding="utf-8")

    listed = adapters.shell_list_directory(
        {
            "workspace_root": str(workspace),
            "path": ".",
        },
        context,
    )
    read = adapters.shell_read_file(
        {
            "workspace_root": str(workspace),
            "path": "a.txt",
            "start_line": 1,
            "end_line": 1,
        },
        context,
    )
    searched = adapters.shell_search_text(
        {
            "workspace_root": str(workspace),
            "path": ".",
            "query": "world",
            "glob": "*.txt",
        },
        context,
    )
    written = adapters.shell_write_file(
        {
            "workspace_root": str(workspace),
            "path": "b.txt",
            "content": "done",
        },
        context,
    )
    env_info = adapters.shell_environment_info(
        {
            "workspace_root": str(workspace),
            "env_keys": ["HOME"],
        },
        context,
    )

    assert listed["entries_count"] >= 1
    assert read["content"].strip() == "hello"
    assert searched["match_count"] == 1
    assert written["bytes_written"] == 4
    assert "python_version" in env_info["outputs"]


def test_template_retrieve_adapter_returns_empty_on_blank_query(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    context = ToolRuntimeContext(settings=settings, allow_mutation=False)
    result = adapters.template_retrieve({"query": "   "}, context)
    assert result == {"templates": [], "message": ""}


def test_template_retrieve_adapter_calls_template_scout_runner(monkeypatch, tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    context = ToolRuntimeContext(settings=settings, allow_mutation=False)
    captured: dict[str, object] = {}

    class _FakeTemplateScoutRunner:
        def __init__(self, *, settings, event_logger) -> None:
            captured["settings"] = settings
            captured["event_logger"] = event_logger

        def run(self, *, query: str, context: ToolRuntimeContext) -> dict[str, object]:
            captured["query"] = query
            captured["context_run_id"] = context.run_id
            return {
                "templates": ["def demo():\n    return 1\n"],
                "message": "模板类型：demo",
            }

    monkeypatch.setattr(adapters, "TemplateScoutRunner", _FakeTemplateScoutRunner)
    result = adapters.template_retrieve({"query": "前缀和"}, context)

    assert captured["query"] == "前缀和"
    assert result["templates"] == ["def demo():\n    return 1\n"]
    assert result["message"] == "模板类型：demo"


def test_workspace_adapters_write_patch_test_and_duel(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    run_root = tmp_path / "outputs" / "demo" / "run_1"
    run_root.mkdir(parents=True, exist_ok=True)
    context = ToolRuntimeContext(
        settings=settings,
        allow_mutation=True,
        metadata={
            "run_root": str(run_root),
            "problem_function_name": "solve",
            "problem_tests": [{"input": {"x": 2}, "expected": 4}],
        },
    )

    write_solution = adapters.workspace_write_solution(
        {"content": "def solve(x: int) -> int:\n    return x + x\n", "__audit_step__": 1},
        context,
    )
    assert write_solution["bytes_written"] > 0

    write_oracle = adapters.workspace_write_oracle(
        {"content": "def solve(x: int) -> int:\n    return x * 2\n", "__audit_step__": 2},
        context,
    )
    assert write_oracle["bytes_written"] > 0

    test_result = adapters.workspace_run_solution_tests({"__audit_step__": 3}, context)
    assert test_result["all_passed"] is True

    dataset = adapters.workspace_generate_duel_dataset(
        {
            "__audit_step__": 4,
            "base_tests": [{"input": {"x": 1}, "expected": 2}],
            "max_cases": 8,
            "max_small_cases": 4,
            "max_extreme_cases": 2,
            "seed": 7,
        },
        context,
    )
    assert Path(dataset["artifact_path"]).exists()
    assert (run_root / "workspace" / "cases.json").exists()

    duel_result = adapters.workspace_run_duel({"__audit_step__": 5, "top_k": 2}, context)
    assert duel_result["all_passed"] is True

    patch_result = adapters.workspace_apply_unified_diff(
        {
            "__audit_step__": 6,
            "patch_text": (
                "--- solution.py\n"
                "+++ solution.py\n"
                "@@ -1,2 +1,2 @@\n"
                " def solve(x: int) -> int:\n"
                "-    return x + x\n"
                "+    return x * 2\n"
            ),
        },
        context,
    )
    assert patch_result["applied"] is True
    assert "solution.py" in patch_result["changed_files"]
    assert (run_root / "patches" / "step_0006.diff").exists()
    assert (run_root / "observations" / "step_0006.json").exists()


def test_workspace_write_solution_accepts_code_alias(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    run_root = tmp_path / "outputs" / "demo" / "run_alias"
    run_root.mkdir(parents=True, exist_ok=True)
    context = ToolRuntimeContext(
        settings=settings,
        allow_mutation=True,
        metadata={"run_root": str(run_root)},
    )

    result = adapters.workspace_write_solution(
        {"code": "def solve(x: int) -> int:\n    return x\n"},
        context,
    )

    assert result["filename"] == "solution.py"
    content = (run_root / "workspace" / "solution.py").read_text(encoding="utf-8")
    assert "def solve" in content
