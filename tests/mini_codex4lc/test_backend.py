from __future__ import annotations

from mini_codex4lc.backend import build_backend
from mini_codex4lc.model import MiniCodexSettings


def test_build_backend_passes_token_budget_and_timeout(monkeypatch, tmp_path) -> None:
    captured: dict[str, object] = {}

    class _FakeBackend:
        pass

    def _fake_openai_backend(**kwargs):
        captured.update(kwargs)
        return _FakeBackend()

    monkeypatch.setattr("mini_codex4lc.backend.OpenAICompatibleBackend", _fake_openai_backend)

    settings = MiniCodexSettings(
        backend="openai",
        model="qwen3-coder-next:latest",
        api_key="ollama",
        base_url="http://localhost:11434/v1",
        api_timeout_seconds=360.0,
        max_output_tokens=12288,
        data_dir=tmp_path / "data",
        outputs_dir=tmp_path / "outputs",
        db_path=tmp_path / "data" / "practice.db",
        log_dir=tmp_path / "logs",
        log_db_path=tmp_path / "logs" / "events.db",
    )

    _ = build_backend(settings)

    assert captured["timeout_seconds"] == 360.0
    assert captured["max_output_tokens"] == 12288
