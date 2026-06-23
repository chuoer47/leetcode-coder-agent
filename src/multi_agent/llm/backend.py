from __future__ import annotations

import json
import time
import uuid
from typing import Any

from activity_log import EventLogger, sanitize_text_snapshot
from openai import BadRequestError, OpenAI, UnprocessableEntityError

from ..errors import LLMError


class BaseLLMBackend:
    backend_name = "base"

    def __init__(self, model: str):
        self.model = model
        self.event_logger: EventLogger | None = None

    def set_event_logger(self, event_logger: EventLogger | None) -> None:
        self.event_logger = event_logger

    def _emit_event(self, event_name: str, level: str = "INFO", **fields: Any) -> None:
        if not self.event_logger:
            return
        self.event_logger.event(event_name, level=level, **fields)

    def chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        metadata: dict[str, Any] | None = None,
    ) -> dict:
        raise NotImplementedError

    def chat_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        metadata: dict[str, Any] | None = None,
    ) -> str:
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


class OpenAICompatibleBackend(BaseLLMBackend):
    backend_name = "openai"

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        timeout_seconds: float = 60.0,
        max_retries: int = 1,
        disable_think: bool | None = None,
        max_output_tokens: int | None = None,
        code_state_max_output_tokens: int | None = None,
        prompt_log_mode: str = "hash",
        code_log_mode: str = "off",
        log_preview_chars: int = 160,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.disable_think = self._resolve_disable_think(disable_think, base_url=base_url, model=model)
        self.max_output_tokens = self._resolve_max_output_tokens(max_output_tokens, base_url=base_url, model=model)
        self.code_state_max_output_tokens = self._resolve_code_state_max_output_tokens(
            code_state_max_output_tokens,
            base_url=base_url,
            model=model,
            base_max_output_tokens=self.max_output_tokens,
        )
        self.prompt_log_mode = prompt_log_mode
        self.code_log_mode = code_log_mode
        self.log_preview_chars = log_preview_chars
        BaseLLMBackend.__init__(self, model)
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

    def chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        metadata: dict[str, Any] | None = None,
    ) -> dict:
        call_id = uuid.uuid4().hex[:12]
        started = time.perf_counter()
        context = metadata or {}
        request_max_output_tokens = self._resolve_request_max_output_tokens(context)
        self._emit_request_event(
            call_id=call_id,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            request_max_output_tokens=request_max_output_tokens,
            context=context,
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        request_kwargs = self._build_request_kwargs(
            messages=messages,
            temperature=temperature,
            request_max_output_tokens=request_max_output_tokens,
        )

        try:
            try:
                resp = self.client.chat.completions.create(**request_kwargs, response_format={"type": "json_object"})
                format_mode = "json_object"
            except Exception as exc:
                if not self._should_retry_without_response_format(exc):
                    raise
                self._emit_event(
                    "llm.request.fallback",
                    level="WARNING",
                    call_id=call_id,
                    reason="response_format_not_supported_or_failed",
                    error_type=type(exc).__name__,
                    error_msg=str(exc),
                    llm_metadata=context,
                )
                resp = self.client.chat.completions.create(**request_kwargs)
                format_mode = "text"
        except Exception as exc:
            duration_ms = round((time.perf_counter() - started) * 1000, 2)
            self._emit_event(
                "llm.error",
                level="ERROR",
                call_id=call_id,
                duration_ms=duration_ms,
                error_type=type(exc).__name__,
                error_msg=str(exc),
                llm_metadata=context,
            )
            raise

        content = resp.choices[0].message.content or "{}"
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        self._emit_response_event(
            call_id=call_id,
            content=content,
            duration_ms=duration_ms,
            response_format_mode=format_mode,
            resp=resp,
            context=context,
        )

        try:
            return parse_json_text(content)
        except Exception as exc:
            self._emit_event(
                "llm.parse_error",
                level="ERROR",
                call_id=call_id,
                error_type=type(exc).__name__,
                error_msg=str(exc),
                response=sanitize_text_snapshot(
                    content,
                    mode="preview",
                    preview_chars=self.log_preview_chars,
                ),
                llm_metadata=context,
            )
            raise LLMError(f"Failed to parse model JSON output: {content}") from exc

    def chat_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        call_id = uuid.uuid4().hex[:12]
        started = time.perf_counter()
        context = metadata or {}
        request_max_output_tokens = self._resolve_request_max_output_tokens(context)
        self._emit_request_event(
            call_id=call_id,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            request_max_output_tokens=request_max_output_tokens,
            context=context,
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        request_kwargs = self._build_request_kwargs(
            messages=messages,
            temperature=temperature,
            request_max_output_tokens=request_max_output_tokens,
        )

        try:
            resp = self.client.chat.completions.create(**request_kwargs)
        except Exception as exc:
            duration_ms = round((time.perf_counter() - started) * 1000, 2)
            self._emit_event(
                "llm.error",
                level="ERROR",
                call_id=call_id,
                duration_ms=duration_ms,
                error_type=type(exc).__name__,
                error_msg=str(exc),
                llm_metadata=context,
            )
            raise

        content = resp.choices[0].message.content or ""
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        self._emit_response_event(
            call_id=call_id,
            content=content,
            duration_ms=duration_ms,
            response_format_mode="text",
            resp=resp,
            context=context,
        )
        return content

    def _emit_request_event(
        self,
        *,
        call_id: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        request_max_output_tokens: int | None,
        context: dict[str, Any],
    ) -> None:
        self._emit_event(
            "llm.request",
            level="DEBUG",
            call_id=call_id,
            temperature=temperature,
            disable_think=self.disable_think,
            max_output_tokens=request_max_output_tokens,
            prompt_system=sanitize_text_snapshot(
                system_prompt,
                mode=self.prompt_log_mode,
                preview_chars=self.log_preview_chars,
            ),
            prompt_user=sanitize_text_snapshot(
                user_prompt,
                mode=self.prompt_log_mode,
                preview_chars=self.log_preview_chars,
            ),
            llm_metadata=context,
        )

    def _emit_response_event(
        self,
        *,
        call_id: str,
        content: str,
        duration_ms: float,
        response_format_mode: str,
        resp: Any,
        context: dict[str, Any],
    ) -> None:
        usage = self._extract_usage(resp)
        self._emit_event(
            "llm.response",
            level="INFO",
            call_id=call_id,
            duration_ms=duration_ms,
            response_format_mode=response_format_mode,
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
            total_tokens=usage.get("total_tokens"),
            response=sanitize_text_snapshot(
                content,
                mode=self.code_log_mode,
                preview_chars=self.log_preview_chars,
            ),
            llm_metadata=context,
        )

    def _build_request_kwargs(
        self,
        *,
        messages: list[dict[str, str]],
        temperature: float,
        request_max_output_tokens: int | None,
    ) -> dict[str, Any]:
        request_kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        if self.disable_think:
            request_kwargs["extra_body"] = {"think": False}
        if request_max_output_tokens is not None:
            request_kwargs["max_tokens"] = int(request_max_output_tokens)
        return request_kwargs

    @staticmethod
    def _extract_usage(resp: Any) -> dict[str, int | None]:
        usage = getattr(resp, "usage", None)
        if usage is None:
            return {
                "prompt_tokens": None,
                "completion_tokens": None,
                "total_tokens": None,
            }

        if isinstance(usage, dict):
            prompt_tokens = usage.get("prompt_tokens")
            completion_tokens = usage.get("completion_tokens")
            total_tokens = usage.get("total_tokens")
        else:
            prompt_tokens = getattr(usage, "prompt_tokens", None)
            completion_tokens = getattr(usage, "completion_tokens", None)
            total_tokens = getattr(usage, "total_tokens", None)

        prompt_value = int(prompt_tokens) if prompt_tokens is not None else None
        completion_value = int(completion_tokens) if completion_tokens is not None else None
        total_value = int(total_tokens) if total_tokens is not None else None
        if total_value is None and prompt_value is not None and completion_value is not None:
            total_value = prompt_value + completion_value
        return {
            "prompt_tokens": prompt_value,
            "completion_tokens": completion_value,
            "total_tokens": total_value,
        }

    @staticmethod
    def _should_retry_without_response_format(exc: Exception) -> bool:
        # 仅当服务明确不支持 response_format 时才降级重试。
        # 对超时/网络错误不做二次请求，避免将一次失败放大为双倍等待。
        return isinstance(exc, (BadRequestError, UnprocessableEntityError))

    @staticmethod
    def _resolve_disable_think(disable_think: bool | None, *, base_url: str, model: str) -> bool:
        if disable_think is not None:
            return bool(disable_think)
        normalized_url = (base_url or "").lower()
        normalized_model = (model or "").strip().lower()
        is_ollama_local = "localhost:11434" in normalized_url or "127.0.0.1:11434" in normalized_url
        return is_ollama_local and normalized_model.startswith("qwen3")

    @staticmethod
    def _resolve_max_output_tokens(max_output_tokens: int | None, *, base_url: str, model: str) -> int | None:
        if max_output_tokens is not None:
            return int(max_output_tokens) if int(max_output_tokens) > 0 else None
        normalized_url = (base_url or "").lower()
        normalized_model = (model or "").strip().lower()
        is_ollama_local = "localhost:11434" in normalized_url or "127.0.0.1:11434" in normalized_url
        if is_ollama_local and normalized_model.startswith("qwen3"):
            # 防止本地小模型输出过长导致超时。
            return 1200
        return None

    @staticmethod
    def _resolve_code_state_max_output_tokens(
        code_state_max_output_tokens: int | None,
        *,
        base_url: str,
        model: str,
        base_max_output_tokens: int | None,
    ) -> int | None:
        if code_state_max_output_tokens is not None:
            value = int(code_state_max_output_tokens)
            return value if value > 0 else None
        normalized_url = (base_url or "").lower()
        normalized_model = (model or "").strip().lower()
        is_ollama_local = "localhost:11434" in normalized_url or "127.0.0.1:11434" in normalized_url
        if is_ollama_local and normalized_model.startswith("qwen3"):
            return max(4096, int(base_max_output_tokens or 0))
        return None

    def _resolve_request_max_output_tokens(self, context: dict[str, Any]) -> int | None:
        state = str(context.get("state", "")).strip().lower()
        if state in {"implement", "finalize", "baseline_direct"} and self.code_state_max_output_tokens is not None:
            return int(self.code_state_max_output_tokens)
        return self.max_output_tokens
