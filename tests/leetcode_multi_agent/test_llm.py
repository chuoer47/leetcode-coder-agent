from __future__ import annotations

from types import SimpleNamespace

from leetcode_multi_agent import llm as llm_module


class _FakeCompletions:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(dict(kwargs))
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content='{"ok": true}')
                )
            ]
        )


class _FakeOpenAIClient:
    def __init__(self) -> None:
        self.completions = _FakeCompletions()
        self.chat = SimpleNamespace(completions=self.completions)


def test_openai_backend_disables_think_for_local_ollama_qwen3(monkeypatch) -> None:
    fake_client = _FakeOpenAIClient()
    monkeypatch.setattr(llm_module, "OpenAI", lambda **_kwargs: fake_client)

    backend = llm_module.OpenAICompatibleBackend(
        api_key="ollama",
        base_url="http://localhost:11434/v1",
        model="qwen3:1.7b",
    )
    payload = backend.chat_json(system_prompt="s", user_prompt="u")

    assert payload.get("ok") is True
    assert fake_client.completions.calls, "应发起一次 LLM 调用"
    first_call = fake_client.completions.calls[0]
    assert first_call.get("extra_body") == {"think": False}
    assert first_call.get("max_tokens") == 1200


def test_openai_backend_uses_higher_limit_for_implement_state(monkeypatch) -> None:
    fake_client = _FakeOpenAIClient()
    monkeypatch.setattr(llm_module, "OpenAI", lambda **_kwargs: fake_client)

    backend = llm_module.OpenAICompatibleBackend(
        api_key="ollama",
        base_url="http://localhost:11434/v1",
        model="qwen3:1.7b",
    )
    payload = backend.chat_json(system_prompt="s", user_prompt="u", metadata={"state": "implement"})

    assert payload.get("ok") is True
    assert fake_client.completions.calls, "应发起一次 LLM 调用"
    first_call = fake_client.completions.calls[0]
    assert first_call.get("max_tokens") == 4096


def test_openai_backend_uses_higher_limit_for_baseline_direct_state(monkeypatch) -> None:
    fake_client = _FakeOpenAIClient()
    monkeypatch.setattr(llm_module, "OpenAI", lambda **_kwargs: fake_client)

    backend = llm_module.OpenAICompatibleBackend(
        api_key="ollama",
        base_url="http://localhost:11434/v1",
        model="qwen3:1.7b",
    )
    payload = backend.chat_json(system_prompt="s", user_prompt="u", metadata={"state": "baseline_direct"})

    assert payload.get("ok") is True
    assert fake_client.completions.calls, "应发起一次 LLM 调用"
    first_call = fake_client.completions.calls[0]
    assert first_call.get("max_tokens") == 4096


def test_openai_backend_keeps_default_for_non_ollama(monkeypatch) -> None:
    fake_client = _FakeOpenAIClient()
    monkeypatch.setattr(llm_module, "OpenAI", lambda **_kwargs: fake_client)

    backend = llm_module.OpenAICompatibleBackend(
        api_key="sk-test",
        base_url="https://api.openai.com/v1",
        model="gpt-4.1-mini",
    )
    payload = backend.chat_json(system_prompt="s", user_prompt="u")

    assert payload.get("ok") is True
    assert fake_client.completions.calls, "应发起一次 LLM 调用"
    first_call = fake_client.completions.calls[0]
    assert "extra_body" not in first_call
    assert "max_tokens" not in first_call
