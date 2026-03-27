from __future__ import annotations

import leetcode_ma_webui.api as api_module
import leetcode_ma_webui.mini_codex4lc.api as mini_api_module
from leetcode_ma_webui.api import create_app


def _make_client():
    app = create_app()
    app.config.update(TESTING=True)
    return app.test_client()


def test_index_and_static_assets() -> None:
    client = _make_client()

    root_resp = client.get("/")
    assert root_resp.status_code == 200
    assert "统一刷题工作台" in root_resp.get_data(as_text=True)

    index_resp = client.get("/leetcode-multi-agent/")
    assert index_resp.status_code == 200
    assert "LeetCode Agent Web Studio" in index_resp.get_data(as_text=True)

    benchmark_resp = client.get("/benchmark/")
    assert benchmark_resp.status_code == 200
    assert "单题 Benchmark" in benchmark_resp.get_data(as_text=True)

    baseline_resp = client.get("/baseline/")
    assert baseline_resp.status_code == 200
    assert "单题 Baseline" in baseline_resp.get_data(as_text=True)

    js_resp = client.get("/static/app.js")
    assert js_resp.status_code == 200
    assert "RUNTIME_API" in js_resp.get_data(as_text=True)

    css_resp = client.get("/static/styles.css")
    assert css_resp.status_code == 200
    assert "--c-main" in css_resp.get_data(as_text=True)

    mini_resp = client.get("/mini-codex4lc/")
    assert mini_resp.status_code == 200
    assert "统一刷题工作台" in mini_resp.get_data(as_text=True)


def test_health_api() -> None:
    client = _make_client()
    resp = client.get("/api/health")
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["ok"] is True
    assert payload["data"]["schema_version"] == "v2"

    mini_resp = client.get("/mini-codex4lc/api/health")
    assert mini_resp.status_code == 200
    mini_payload = mini_resp.get_json()
    assert mini_payload["ok"] is True
    assert mini_payload["data"]["project"] == "mini_codex4lc"


def test_run_api_success(monkeypatch) -> None:
    client = _make_client()
    captured = {}

    def fake_run_problem(payload):
        captured["payload"] = payload
        return {
            "run_id": "20260314_demo",
            "slug": "two-sum",
            "title": "两数之和",
            "backend": "openai",
            "model": "qwen",
            "solver_passed": True,
            "final_passed": True,
            "solver_pass_count": 3,
            "final_pass_count": 3,
            "total_tests": 3,
            "output_dir": "outputs/two-sum/20260314_demo",
            "winner_solver_id": "solver-baseline",
            "candidates_count": 3,
            "winner_vote_total": 97.5,
        }

    monkeypatch.setattr(api_module.services, "run_problem", fake_run_problem)

    req = {
        "problem_path": "examples/problems/two_sum.json",
        "backend": "openai",
        "profiles": "baseline,optimized",
        "llm_parallel": False,
    }
    resp = client.post("/api/run", json=req)
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["ok"] is True
    assert payload["data"]["slug"] == "two-sum"
    assert captured["payload"] == req


def test_run_api_bad_request(monkeypatch) -> None:
    client = _make_client()

    def fake_run_problem(_payload):
        raise FileNotFoundError("题目文件不存在")

    monkeypatch.setattr(api_module.services, "run_problem", fake_run_problem)

    resp = client.post("/api/run", json={"problem_path": "missing.json"})
    assert resp.status_code == 400
    payload = resp.get_json()
    assert payload["ok"] is False
    assert payload["error"]["type"] == "FileNotFoundError"


def test_run_all_api_success(monkeypatch) -> None:
    client = _make_client()

    def fake_run_all(payload):
        assert payload["problems_dir"] == "examples/problems"
        return {
            "total": 2,
            "failed": 0,
            "passed": 2,
            "items": [
                {"slug": "two-sum", "final_passed": True},
                {"slug": "binary-search", "final_passed": True},
            ],
        }

    monkeypatch.setattr(api_module.services, "run_all", fake_run_all)

    resp = client.post("/api/run-all", json={"problems_dir": "examples/problems"})
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["ok"] is True
    assert payload["data"]["total"] == 2


def test_run_leetcode_api(monkeypatch) -> None:
    client = _make_client()

    def fake_run_leetcode(payload):
        assert payload["url"] == "two-sum"
        return {
            "fetch": {"slug": "two-sum", "normalized_path": "data/leetcode/normalized/two-sum.json"},
            "summary": {"slug": "two-sum", "final_passed": True},
        }

    monkeypatch.setattr(api_module.services, "run_leetcode", fake_run_leetcode)
    resp = client.post("/api/run-leetcode", json={"url": "two-sum"})
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["ok"] is True
    assert payload["data"]["summary"]["slug"] == "two-sum"


def test_list_runs_and_score_trend(monkeypatch) -> None:
    client = _make_client()

    def fake_list_runs(limit: int):
        assert limit == 12
        return [{"run_id": "r1", "slug": "two-sum", "pass": "3/3"}]

    def fake_score_trend(limit: int):
        assert limit == 12
        return [{"run_id": "r1", "slug": "two-sum", "score_total": 96.2}]

    monkeypatch.setattr(api_module.services, "list_runs", fake_list_runs)
    monkeypatch.setattr(api_module.services, "score_trend", fake_score_trend)

    runs_resp = client.get("/api/list-runs?limit=12")
    assert runs_resp.status_code == 200
    runs_payload = runs_resp.get_json()
    assert runs_payload["ok"] is True
    assert runs_payload["data"][0]["slug"] == "two-sum"

    trend_resp = client.get("/api/score-trend?limit=12")
    assert trend_resp.status_code == 200
    trend_payload = trend_resp.get_json()
    assert trend_payload["ok"] is True
    assert trend_payload["data"][0]["score_total"] == 96.2


def test_fetch_leetcode_api(monkeypatch) -> None:
    client = _make_client()

    def fake_fetch(payload):
        assert payload["url"] == "string-to-integer-atoi"
        return {
            "slug": "string-to-integer-atoi",
            "title": "字符串转换整数 (atoi)",
            "tests_count": 5,
            "cache_hit": False,
            "raw_path": "data/leetcode/raw/string-to-integer-atoi.raw.json",
            "normalized_path": "data/leetcode/normalized/string-to-integer-atoi.json",
        }

    monkeypatch.setattr(api_module.services, "fetch_leetcode", fake_fetch)

    resp = client.post("/api/fetch-leetcode", json={"url": "string-to-integer-atoi", "refresh": True})
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["ok"] is True
    assert payload["data"]["tests_count"] == 5


def test_prepare_submit_api(monkeypatch) -> None:
    client = _make_client()

    def fake_prepare_submit(payload):
        assert payload["output_dir"] == "outputs/two-sum/demo"
        return {
            "schema_version": "v1",
            "slug": "two-sum",
            "title": "两数之和",
            "question_id": "1",
            "function_name": "twoSum",
            "lang": "python3",
            "typed_code": "class Solution:\\n    pass\\n",
            "typed_code_preview": "class Solution:\\n    pass\\n",
            "confirm_token": "abc",
            "submit_endpoint": "https://leetcode.cn/problems/two-sum/submit/",
            "status_endpoint_template": "https://leetcode.cn/submissions/detail/{submission_id}/check/",
        }

    monkeypatch.setattr(api_module.services, "prepare_submit", fake_prepare_submit)

    resp = client.post("/api/prepare-submit", json={"output_dir": "outputs/two-sum/demo"})
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["ok"] is True
    assert payload["data"]["slug"] == "two-sum"


def test_submit_leetcode_api(monkeypatch) -> None:
    client = _make_client()

    def fake_submit(payload):
        assert "confirm" not in payload
        return {
            "schema_version": "v2",
            "slug": "two-sum",
            "question_id": "1",
            "submission_id": "123",
            "status_endpoint": "https://leetcode.cn/submissions/detail/123/check/",
        }

    monkeypatch.setattr(api_module.services, "submit_leetcode", fake_submit)
    resp = client.post(
        "/api/submit-leetcode",
        json={
            "slug": "two-sum",
            "question_id": "1",
            "typed_code": "class Solution: pass",
        },
    )
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["ok"] is True
    assert payload["data"]["submission_id"] == "123"


def test_submit_leetcode_auto_api(monkeypatch) -> None:
    client = _make_client()

    def fake_submit_auto(payload):
        assert payload["output_dir"] == "outputs/two-sum/demo"
        return {
            "prepared": {"slug": "two-sum"},
            "submitted": {"submission_id": "123"},
            "status": {"state": "SUCCESS"},
        }

    monkeypatch.setattr(api_module.services, "submit_leetcode_auto", fake_submit_auto)
    resp = client.post(
        "/api/submit-leetcode-auto",
        json={"output_dir": "outputs/two-sum/demo", "wait": True},
    )
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["ok"] is True
    assert payload["data"]["submitted"]["submission_id"] == "123"


def test_mini_run_api(monkeypatch) -> None:
    client = _make_client()

    def fake_run_problem(payload):
        assert payload["problem_path"] == "examples/problems/two_sum.json"
        return {
            "run_id": "mini_r1",
            "slug": "two-sum",
            "title": "两数之和",
            "backend": "openai",
            "model": "qwen3-coder-next:latest",
            "output_dir": "outputs/mini_codex4lc/two-sum/mini_r1",
            "final_passed": True,
            "final_pass_count": 3,
            "total_tests": 3,
            "steps_taken": 8,
            "tool_calls": 3,
            "tool_errors": 0,
            "stopped_reason": "final_answer",
        }

    monkeypatch.setattr(mini_api_module.services, "run_problem", fake_run_problem)
    resp = client.post("/mini-codex4lc/api/run", json={"problem_path": "examples/problems/two_sum.json"})
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["ok"] is True
    assert payload["data"]["slug"] == "two-sum"


def test_mini_fetch_and_submit_api(monkeypatch) -> None:
    client = _make_client()

    monkeypatch.setattr(
        mini_api_module.services,
        "fetch_leetcode",
        lambda payload: {"slug": "two-sum", "normalized_path": "data/mini_codex4lc/leetcode/normalized/two-sum.json"},
    )
    monkeypatch.setattr(
        mini_api_module.services,
        "submit_leetcode_auto",
        lambda payload: {"prepared": {"slug": "two-sum"}, "submitted": {"submission_id": "321"}},
    )

    fetch_resp = client.post("/mini-codex4lc/api/fetch-leetcode", json={"url": "two-sum"})
    assert fetch_resp.status_code == 200
    assert fetch_resp.get_json()["data"]["slug"] == "two-sum"

    submit_resp = client.post("/mini-codex4lc/api/submit-leetcode-auto", json={"output_dir": "outputs/mini/two-sum"})
    assert submit_resp.status_code == 200
    assert submit_resp.get_json()["data"]["submitted"]["submission_id"] == "321"


def test_submission_status_api(monkeypatch) -> None:
    client = _make_client()

    def fake_status(payload):
        assert payload["slug"] == "two-sum"
        assert payload["submission_id"] == "123"
        return {"schema_version": "v1", "state": "SUCCESS", "status_msg": "Accepted"}

    monkeypatch.setattr(api_module.services, "submission_status", fake_status)
    resp = client.get("/api/submission-status?slug=two-sum&submission_id=123")
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["ok"] is True
    assert payload["data"]["state"] == "SUCCESS"


def test_benchmark_api(monkeypatch) -> None:
    client = _make_client()

    def fake_run_single_benchmark(payload):
        assert payload["problem_path"] == "examples/problems/two_sum.json"
        return {
            "experiment_id": "bench_demo",
            "report_path": "data/leetcode_benchmark/reports/bench_demo/comparison_report.md",
            "comparison": {
                "slug": "two-sum",
                "baseline_local": "4/4",
                "agent_local": "4/4",
                "baseline_online": "AC",
                "agent_online": "AC",
            },
        }

    monkeypatch.setattr(api_module.benchmark_services, "run_single_benchmark", fake_run_single_benchmark)

    resp = client.post("/api/benchmark", json={"problem_path": "examples/problems/two_sum.json"})
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["ok"] is True
    assert payload["data"]["comparison"]["slug"] == "two-sum"


def test_baseline_api(monkeypatch) -> None:
    client = _make_client()

    def fake_run_single_baseline(payload):
        assert payload["problem_path"] == "examples/problems/two_sum.json"
        return {
            "experiment_id": "baseline_demo",
            "baseline": {
                "slug": "two-sum",
                "local_eval": {"passed_tests": 4, "total_tests": 4},
                "online_submission": {"accepted": True, "status_msg": "Accepted"},
            },
        }

    monkeypatch.setattr(api_module.benchmark_services, "run_single_baseline", fake_run_single_baseline)

    resp = client.post("/api/baseline", json={"problem_path": "examples/problems/two_sum.json"})
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["ok"] is True
    assert payload["data"]["baseline"]["slug"] == "two-sum"
