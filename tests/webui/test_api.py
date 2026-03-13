from __future__ import annotations

import leetcode_ma_webui.api as api_module
from leetcode_ma_webui.api import create_app


def _make_client():
    app = create_app()
    app.config.update(TESTING=True)
    return app.test_client()


def test_index_and_static_assets() -> None:
    client = _make_client()

    index_resp = client.get("/")
    assert index_resp.status_code == 200
    assert "LeetCode Multi-Agent 控制台" in index_resp.get_data(as_text=True)

    js_resp = client.get("/static/app.js")
    assert js_resp.status_code == 200
    assert "requestJSON" in js_resp.get_data(as_text=True)

    css_resp = client.get("/static/styles.css")
    assert css_resp.status_code == 200
    assert "--accent" in css_resp.get_data(as_text=True)


def test_health_api() -> None:
    client = _make_client()
    resp = client.get("/api/health")
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["ok"] is True
    assert payload["data"]["schema_version"] == "v1"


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
