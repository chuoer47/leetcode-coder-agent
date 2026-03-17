from __future__ import annotations

from leetcode_multi_agent.errors import LLMError
from leetcode_multi_agent.llm import BaseLLMBackend, OpenAICompatibleBackend
from leetcode_multi_agent.model import Settings


def build_backend(settings: Settings) -> BaseLLMBackend:
    if settings.backend != "openai":
        raise LLMError(f"Unsupported backend: {settings.backend}. Only 'openai' compatible API is supported.")
    return OpenAICompatibleBackend(
        api_key=settings.api_key,
        base_url=settings.base_url,
        model=settings.model,
        timeout_seconds=settings.api_timeout_seconds,
        max_retries=settings.api_max_retries,
        prompt_log_mode=settings.log_prompt_mode,
        code_log_mode=settings.log_code_mode,
        log_preview_chars=settings.log_preview_chars,
    )
