from __future__ import annotations

import time
import uuid
from typing import Any

from .model import ToolCallRequest, ToolCallResult, ToolError, ToolRouteDecision, ToolRuntimeContext
from .registry import ToolRegistry
from .router import ToolRouter


class ToolExecutor:
    def __init__(self, registry: ToolRegistry, router: ToolRouter | None = None):
        self.registry = registry
        self.router = router or ToolRouter(registry)

    def execute(self, request: ToolCallRequest, context: ToolRuntimeContext | None = None) -> ToolCallResult:
        runtime = context or ToolRuntimeContext()
        call_id = request.call_id.strip() or uuid.uuid4().hex
        started = time.perf_counter()

        try:
            route = self.router.route(request)
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - started) * 1000
            return ToolCallResult(
                tool_name=request.tool_name,
                call_id=call_id,
                success=False,
                attempts=0,
                error=self._build_error(exc),
                duration_ms=elapsed_ms,
            )

        result = self._execute_routed(
            route=route,
            request=ToolCallRequest(
                tool_name=request.tool_name,
                arguments=request.arguments,
                call_id=call_id,
                metadata=request.metadata,
            ),
            context=runtime,
            allow_degrade=True,
        )
        result.duration_ms = (time.perf_counter() - started) * 1000
        return result

    def _execute_routed(
        self,
        route: ToolRouteDecision,
        request: ToolCallRequest,
        context: ToolRuntimeContext,
        allow_degrade: bool,
    ) -> ToolCallResult:
        definition = route.definition

        if definition.approval_required and not context.is_tool_approved(definition.name, request):
            return ToolCallResult(
                tool_name=definition.name,
                call_id=request.call_id,
                success=False,
                attempts=0,
                routed_source=route.source,
                sandbox=self._resolve_sandbox(definition, context),
                error=ToolError(
                    error_type="ApprovalDenied",
                    message=f"工具调用需要审批: {definition.name}",
                    retryable=False,
                ),
            )

        attempts = max(1, int(definition.retry_attempts))
        selected_sandbox = self._resolve_sandbox(definition, context)
        last_exc: Exception | None = None

        for idx in range(1, attempts + 1):
            try:
                output = definition.handler(
                    self._build_handler_arguments(
                        request=request,
                        sandbox=selected_sandbox,
                        timeout_seconds=definition.timeout_seconds,
                    ),
                    context,
                )
                return ToolCallResult(
                    tool_name=definition.name,
                    call_id=request.call_id,
                    success=True,
                    attempts=idx,
                    output=output,
                    routed_source=route.source,
                    sandbox=selected_sandbox,
                )
            except Exception as exc:
                last_exc = exc
                if idx < attempts and definition.retry_backoff_seconds > 0:
                    time.sleep(definition.retry_backoff_seconds)

        if allow_degrade and definition.degrade_to:
            fallback_result = self._run_fallback(
                degrade_to=definition.degrade_to,
                request=request,
                context=context,
                from_tool=definition.name,
            )
            if fallback_result is not None:
                return fallback_result

        assert last_exc is not None
        return ToolCallResult(
            tool_name=definition.name,
            call_id=request.call_id,
            success=False,
            attempts=attempts,
            routed_source=route.source,
            sandbox=selected_sandbox,
            error=self._build_error(last_exc),
        )

    def _run_fallback(
        self,
        degrade_to: str,
        request: ToolCallRequest,
        context: ToolRuntimeContext,
        from_tool: str,
    ) -> ToolCallResult | None:
        fallback_request = ToolCallRequest(
            tool_name=degrade_to,
            arguments=dict(request.arguments),
            call_id=request.call_id,
            metadata=dict(request.metadata),
        )
        try:
            fallback_route = self.router.route(fallback_request)
        except Exception:
            return None

        result = self._execute_routed(
            route=fallback_route,
            request=fallback_request,
            context=context,
            allow_degrade=False,
        )
        result.metadata["degraded_from"] = from_tool
        return result

    @staticmethod
    def _resolve_sandbox(definition, context: ToolRuntimeContext) -> str:
        if context.sandbox_preference:
            return context.sandbox_preference
        configured = str(definition.sandbox or "").strip().lower()
        if definition.readonly:
            # 只读工具默认不进沙盒；仅当配置显式指定 process/nsjail 时启用沙盒。
            if configured in {"process", "nsjail"}:
                return configured
            return "none"
        return configured or "auto"

    @staticmethod
    def _build_handler_arguments(
        request: ToolCallRequest,
        sandbox: str,
        timeout_seconds: float | None,
    ) -> dict[str, Any]:
        payload = dict(request.arguments)
        payload.setdefault("__sandbox__", sandbox)
        if timeout_seconds is not None and "timeout_seconds" not in payload:
            payload["timeout_seconds"] = timeout_seconds
        return payload

    @staticmethod
    def _build_error(exc: Exception) -> ToolError:
        error_type = type(exc).__name__
        retryable = isinstance(exc, (TimeoutError, ConnectionError))
        return ToolError(
            error_type=error_type,
            message=str(exc),
            retryable=retryable,
        )
