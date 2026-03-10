from __future__ import annotations

import json
from dataclasses import dataclass

from openai import OpenAI


class LLMError(RuntimeError):
    pass


class BaseLLMBackend:
    backend_name = "base"

    def __init__(self, model: str):
        self.model = model

    def chat_json(self, system_prompt: str, user_prompt: str, temperature: float = 0.2) -> dict:
        raise NotImplementedError


def parse_json_text(text: str) -> dict:
    candidate = text.strip()
    if candidate.startswith("```"):
        candidate = candidate.strip("`")
        if candidate.startswith("json"):
            candidate = candidate[len("json") :].strip()
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        start = candidate.find("{")
        end = candidate.rfind("}")
        if start >= 0 and end > start:
            return json.loads(candidate[start : end + 1])
        raise


@dataclass
class OpenAICompatibleBackend(BaseLLMBackend):
    api_key: str
    base_url: str
    model: str
    timeout_seconds: float = 60.0
    max_retries: int = 1

    backend_name = "openai"

    def __post_init__(self) -> None:
        if not self.api_key:
            raise LLMError("Missing API key. Set LLM_API_KEY or OPENAI_API_KEY.")
        kwargs = {
            "api_key": self.api_key,
            "timeout": self.timeout_seconds,
            "max_retries": self.max_retries,
        }
        if self.base_url:
            kwargs["base_url"] = self.base_url
        self.client = OpenAI(**kwargs)

    def chat_json(self, system_prompt: str, user_prompt: str, temperature: float = 0.2) -> dict:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                response_format={"type": "json_object"},
            )
        except Exception:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
            )

        content = resp.choices[0].message.content or "{}"
        try:
            return parse_json_text(content)
        except Exception as exc:
            raise LLMError(f"Failed to parse model JSON output: {content}") from exc


@dataclass
class StubBackend(BaseLLMBackend):
    model: str = "stub"

    backend_name = "stub"

    def chat_json(self, system_prompt: str, user_prompt: str, temperature: float = 0.0) -> dict:
        return {}
