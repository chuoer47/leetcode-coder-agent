from __future__ import annotations

from collections.abc import Callable
from functools import wraps
from typing import Any

PayloadInterceptor = Callable[[dict[str, Any], dict[str, Any]], dict[str, Any]]


def with_payload_interceptors(*interceptors: PayloadInterceptor):
    """轻量 AOP：对 payload 构建函数进行前后拦截处理。"""

    def decorator(func: Callable[..., dict[str, Any]]):
        @wraps(func)
        def wrapper(*args, **kwargs) -> dict[str, Any]:
            payload = func(*args, **kwargs)
            context = {
                "function": func.__name__,
                "args": args,
                "kwargs": kwargs,
            }
            for interceptor in interceptors:
                payload = interceptor(payload, context)
            return payload

        return wrapper

    return decorator
