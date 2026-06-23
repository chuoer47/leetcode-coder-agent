"""共享测试 fixtures 和 factories。

所有子目录的测试都可以直接使用这些 fixtures。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from multi_agent.model import Settings, TestCase, TestCaseResult, RunResult


# ---------------------------------------------------------------------------
# Settings fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def ma_settings(tmp_path: Path) -> Settings:
    """Multi-agent Settings，适合大多数测试场景。"""
    return Settings(
        backend="openai",
        model="qwen-local",
        api_key="ollama",
        base_url="http://localhost:11434/v1",
        sandbox_backend="process",
        data_dir=tmp_path / "data",
        outputs_dir=tmp_path / "outputs",
        db_path=tmp_path / "data" / "practice.db",
        log_dir=tmp_path / "logs",
        log_db_path=tmp_path / "logs" / "events.db",
    )


@pytest.fixture
def ra_settings(tmp_path: Path):
    """React-agent ReactAgentSettings。"""
    from react_agent import ReactAgentSettings
    return ReactAgentSettings(
        backend="openai",
        model="qwen-local",
        api_key="ollama",
        base_url="http://localhost:11434/v1",
        sandbox_backend="process",
        data_dir=tmp_path / "data",
        outputs_dir=tmp_path / "outputs",
        db_path=tmp_path / "data" / "practice.db",
        log_dir=tmp_path / "logs",
        log_db_path=tmp_path / "logs" / "events.db",
    )


# ---------------------------------------------------------------------------
# Domain object factories
# ---------------------------------------------------------------------------

@pytest.fixture
def make_test_case():
    """工厂：创建 TestCase。"""
    def _make(input_dict: dict, expected: Any) -> TestCase:
        return TestCase(input=input_dict, expected=expected)
    return _make


@pytest.fixture
def make_run_result():
    """工厂：创建 RunResult。"""
    def _make(passed: int, total: int, *, runtime_error: str = "") -> RunResult:
        results = [
            TestCaseResult(
                index=i,
                passed=(i < passed),
                input={},
                expected=None,
                actual=None,
                error="",
            )
            for i in range(total)
        ]
        return RunResult(
            results=results,
            runtime_error=runtime_error,
            runtime_error_type="" if not runtime_error else "RuntimeError",
            elapsed_ms=100.0,
        )
    return _make


# ---------------------------------------------------------------------------
# Fake LLM backend
# ---------------------------------------------------------------------------

class FakeBackend:
    """可复用的假 LLM 后端，按顺序返回预设响应。"""

    def __init__(self, responses: list[dict[str, Any]]) -> None:
        self.responses = list(responses)
        self._event_logger = None
        self.backend_name = "fake"
        self.model = "fake-model"

    def set_event_logger(self, event_logger) -> None:
        self._event_logger = event_logger

    def chat_json(self, *args, **kwargs) -> dict[str, Any]:
        assert self.responses, "FakeBackend: no more responses"
        return self.responses.pop(0)

    def chat_text(self, *args, **kwargs) -> str:
        assert self.responses, "FakeBackend: no more responses"
        resp = self.responses.pop(0)
        import json
        return json.dumps(resp)


@pytest.fixture
def fake_backend():
    """工厂：创建 FakeBackend。"""
    def _make(responses: list[dict[str, Any]]) -> FakeBackend:
        return FakeBackend(responses)
    return _make
