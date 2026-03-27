from __future__ import annotations

from typing import Any

from flask import Flask, jsonify, request

from .mini_codex4lc import create_blueprint as create_mini_blueprint

from . import benchmark_services, services


def _ok(data: Any, status_code: int = 200):
    return jsonify({"ok": True, "data": data}), status_code


def _error(exc: Exception, status_code: int = 500):
    return (
        jsonify(
            {
                "ok": False,
                "error": {
                    "type": type(exc).__name__,
                    "message": str(exc),
                },
            }
        ),
        status_code,
    )


def create_app() -> Flask:
    app = Flask(__name__, static_folder="static", static_url_path="/static")
    app.config["JSON_AS_ASCII"] = False
    app.register_blueprint(create_mini_blueprint())

    def _app_shell():
        return app.send_static_file("index.html")

    @app.get("/")
    def index():
        return _app_shell()

    @app.get("/leetcode-multi-agent")
    @app.get("/leetcode-multi-agent/")
    def lma_index():
        return _app_shell()

    @app.get("/benchmark")
    @app.get("/benchmark/")
    def benchmark_index():
        return _app_shell()

    @app.get("/baseline")
    @app.get("/baseline/")
    def baseline_index():
        return _app_shell()

    @app.get("/api/health")
    def health():
        return _ok({"status": "up", "schema_version": "v2"})

    @app.post("/api/run")
    def run_problem_api():
        payload = request.get_json(silent=True) or {}
        try:
            return _ok(services.run_problem(payload))
        except (ValueError, FileNotFoundError) as exc:
            return _error(exc, 400)
        except Exception as exc:
            return _error(exc, 500)

    @app.post("/api/run-leetcode")
    def run_leetcode_api():
        payload = request.get_json(silent=True) or {}
        try:
            return _ok(services.run_leetcode(payload))
        except (ValueError, FileNotFoundError) as exc:
            return _error(exc, 400)
        except Exception as exc:
            return _error(exc, 500)

    @app.post("/api/run-all")
    def run_all_api():
        payload = request.get_json(silent=True) or {}
        try:
            return _ok(services.run_all(payload))
        except (ValueError, FileNotFoundError) as exc:
            return _error(exc, 400)
        except Exception as exc:
            return _error(exc, 500)

    @app.get("/api/list-runs")
    def list_runs_api():
        try:
            limit = int(request.args.get("limit", "20"))
            return _ok(services.list_runs(limit=limit))
        except ValueError as exc:
            return _error(exc, 400)
        except Exception as exc:
            return _error(exc, 500)

    @app.get("/api/score-trend")
    def score_trend_api():
        try:
            limit = int(request.args.get("limit", "30"))
            return _ok(services.score_trend(limit=limit))
        except ValueError as exc:
            return _error(exc, 400)
        except Exception as exc:
            return _error(exc, 500)

    @app.post("/api/fetch-leetcode")
    def fetch_leetcode_api():
        payload = request.get_json(silent=True) or {}
        try:
            return _ok(services.fetch_leetcode(payload))
        except (ValueError, FileNotFoundError) as exc:
            return _error(exc, 400)
        except Exception as exc:
            return _error(exc, 500)

    @app.post("/api/prepare-submit")
    def prepare_submit_api():
        payload = request.get_json(silent=True) or {}
        try:
            return _ok(services.prepare_submit(payload))
        except (ValueError, FileNotFoundError) as exc:
            return _error(exc, 400)
        except Exception as exc:
            return _error(exc, 500)

    @app.post("/api/submit-leetcode")
    def submit_leetcode_api():
        payload = request.get_json(silent=True) or {}
        try:
            return _ok(services.submit_leetcode(payload))
        except (ValueError, FileNotFoundError) as exc:
            return _error(exc, 400)
        except Exception as exc:
            return _error(exc, 500)

    @app.post("/api/submit-leetcode-auto")
    def submit_leetcode_auto_api():
        payload = request.get_json(silent=True) or {}
        try:
            return _ok(services.submit_leetcode_auto(payload))
        except (ValueError, FileNotFoundError) as exc:
            return _error(exc, 400)
        except Exception as exc:
            return _error(exc, 500)

    @app.get("/api/submission-status")
    def submission_status_api():
        payload = {
            "slug": request.args.get("slug", ""),
            "submission_id": request.args.get("submission_id", ""),
            "timeout": request.args.get("timeout", ""),
        }
        try:
            return _ok(services.submission_status(payload))
        except (ValueError, FileNotFoundError) as exc:
            return _error(exc, 400)
        except Exception as exc:
            return _error(exc, 500)

    @app.post("/api/benchmark")
    def benchmark_api():
        payload = request.get_json(silent=True) or {}
        try:
            return _ok(benchmark_services.run_single_benchmark(payload))
        except (ValueError, FileNotFoundError) as exc:
            return _error(exc, 400)
        except Exception as exc:
            return _error(exc, 500)

    @app.post("/api/baseline")
    def baseline_api():
        payload = request.get_json(silent=True) or {}
        try:
            return _ok(benchmark_services.run_single_baseline(payload))
        except (ValueError, FileNotFoundError) as exc:
            return _error(exc, 400)
        except Exception as exc:
            return _error(exc, 500)

    return app
