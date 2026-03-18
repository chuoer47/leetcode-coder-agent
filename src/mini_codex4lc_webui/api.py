from __future__ import annotations

from typing import Any

from flask import Blueprint, jsonify, request

from . import services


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


def create_blueprint() -> Blueprint:
    bp = Blueprint(
        "mini_codex4lc_webui",
        __name__,
        url_prefix="/mini-codex4lc",
        static_folder="static",
        static_url_path="/static",
    )

    @bp.get("/")
    def index():
        return bp.send_static_file("index.html")

    @bp.get("/api/health")
    def health():
        return _ok({"status": "up", "schema_version": "v2", "project": "mini_codex4lc"})

    @bp.post("/api/run")
    def run_problem_api():
        payload = request.get_json(silent=True) or {}
        try:
            return _ok(services.run_problem(payload))
        except (ValueError, FileNotFoundError) as exc:
            return _error(exc, 400)
        except Exception as exc:
            return _error(exc, 500)

    @bp.post("/api/fetch-leetcode")
    def fetch_leetcode_api():
        payload = request.get_json(silent=True) or {}
        try:
            return _ok(services.fetch_leetcode(payload))
        except (ValueError, FileNotFoundError) as exc:
            return _error(exc, 400)
        except Exception as exc:
            return _error(exc, 500)

    @bp.post("/api/run-leetcode")
    def run_leetcode_api():
        payload = request.get_json(silent=True) or {}
        try:
            return _ok(services.run_leetcode(payload))
        except (ValueError, FileNotFoundError) as exc:
            return _error(exc, 400)
        except Exception as exc:
            return _error(exc, 500)

    @bp.post("/api/prepare-submit")
    def prepare_submit_api():
        payload = request.get_json(silent=True) or {}
        try:
            return _ok(services.prepare_submit(payload))
        except (ValueError, FileNotFoundError) as exc:
            return _error(exc, 400)
        except Exception as exc:
            return _error(exc, 500)

    @bp.post("/api/submit-leetcode-auto")
    def submit_leetcode_auto_api():
        payload = request.get_json(silent=True) or {}
        try:
            return _ok(services.submit_leetcode_auto(payload))
        except (ValueError, FileNotFoundError) as exc:
            return _error(exc, 400)
        except Exception as exc:
            return _error(exc, 500)

    @bp.get("/api/submission-status")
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

    return bp
