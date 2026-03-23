from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

from activity_log import EventLogger, NOOP_EVENT_LOGGER


def _clean_text(value: Any, *, limit: int = 1200) -> str:
    text = str(value or "").strip()
    if len(text) > limit:
        return text[:limit]
    return text


def _normalize_url(raw_url: Any) -> str:
    text = str(raw_url or "").strip()
    if not text:
        return ""
    if text.startswith("http://") or text.startswith("https://"):
        return text
    return ""


def _url_source(url: str) -> str:
    if not url:
        return ""
    try:
        return urlparse(url).netloc
    except Exception:
        return ""


def _safe_int(value: Any, default: int) -> int:
    try:
        return int(value)
    except Exception:
        return default


def _normalize_organic_results(payload: dict[str, Any], top_k: int) -> list[dict[str, Any]]:
    raw_items = payload.get("organic_results")
    if not isinstance(raw_items, list):
        return []

    normalized: list[dict[str, Any]] = []
    for idx, item in enumerate(raw_items, start=1):
        if not isinstance(item, dict):
            continue

        url = _normalize_url(item.get("link") or item.get("url"))
        title = _clean_text(item.get("title"), limit=300)
        snippet = _clean_text(item.get("snippet"), limit=1200)
        date = _clean_text(item.get("date"), limit=64)
        position = _safe_int(item.get("position"), idx)

        normalized.append(
            {
                "title": title,
                "url": url,
                "snippet": snippet,
                "source": _clean_text(item.get("source"), limit=120) or _url_source(url),
                "position": position,
                "date": date,
            }
        )
        if len(normalized) >= top_k:
            break

    return normalized


def _cache_file_path(
    *,
    cache_dir: Path,
    query: str,
    engine: str,
    gl: str,
    hl: str,
    top_k: int,
) -> Path:
    payload = json.dumps(
        {
            "query": query,
            "engine": engine,
            "gl": gl,
            "hl": hl,
            "top_k": top_k,
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return cache_dir / f"serp_{digest}.json"


def _load_cache(cache_file: Path, ttl_seconds: int) -> dict[str, Any] | None:
    if not cache_file.exists() or not cache_file.is_file():
        return None
    if ttl_seconds <= 0:
        return None

    now = time.time()
    age = now - cache_file.stat().st_mtime
    if age > ttl_seconds:
        return None

    try:
        payload = json.loads(cache_file.read_text(encoding="utf-8"))
    except Exception:
        return None
    if not isinstance(payload, dict):
        return None
    return payload


def _write_cache(cache_file: Path, payload: dict[str, Any]) -> None:
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def search_serpapi(
    *,
    query: str,
    api_key: str,
    top_k: int = 5,
    timeout_seconds: float = 20.0,
    base_url: str = "https://serpapi.com/search.json",
    engine: str = "google",
    gl: str = "cn",
    hl: str = "zh-cn",
    cache_dir: Path | None = None,
    cache_ttl_seconds: int = 1800,
    enable_cache: bool = True,
    event_logger: EventLogger | None = None,
) -> dict[str, Any]:
    logger = event_logger or NOOP_EVENT_LOGGER

    query_text = _clean_text(query, limit=300)
    if not query_text:
        raise ValueError("query 不能为空")

    key = str(api_key or "").strip()
    if not key:
        raise ValueError("SERPAPI_API_KEY 未配置")

    top_k = max(1, min(20, int(top_k)))
    timeout_seconds = max(1.0, float(timeout_seconds))
    engine_text = _clean_text(engine, limit=64) or "google"
    gl_text = _clean_text(gl, limit=16)
    hl_text = _clean_text(hl, limit=16)

    started = time.perf_counter()
    logger.event(
        "execution.serp_search.start",
        status="start",
        component="execution",
        provider="serpapi",
        query=query_text,
        top_k=top_k,
        timeout_seconds=timeout_seconds,
    )

    cache_file: Path | None = None
    if enable_cache and cache_dir is not None:
        cache_file = _cache_file_path(
            cache_dir=cache_dir,
            query=query_text,
            engine=engine_text,
            gl=gl_text,
            hl=hl_text,
            top_k=top_k,
        )
        cached = _load_cache(cache_file, int(cache_ttl_seconds))
        if cached is not None:
            cached["from_cache"] = True
            cached["elapsed_ms"] = round((time.perf_counter() - started) * 1000, 2)
            logger.event(
                "execution.serp_search.end",
                status="ok",
                component="execution",
                provider="serpapi",
                from_cache=True,
                total=int(cached.get("total", 0) or 0),
                duration_ms=cached["elapsed_ms"],
            )
            return cached

    params: dict[str, str | int] = {
        "engine": engine_text,
        "q": query_text,
        "api_key": key,
        "num": top_k,
    }
    if gl_text:
        params["gl"] = gl_text
    if hl_text:
        params["hl"] = hl_text

    url = f"{base_url}?{urlencode(params)}"
    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "leetcode-multi-agent/serp-search-v1",
        },
        method="GET",
    )

    try:
        with urlopen(request, timeout=timeout_seconds) as response:
            body = response.read().decode("utf-8", errors="replace")
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        if exc.code in {401, 403}:
            raise PermissionError(f"SerpAPI 鉴权失败（HTTP {exc.code}）: {detail[:240]}") from exc
        if exc.code == 429:
            raise TimeoutError(f"SerpAPI 触发限流（HTTP 429）: {detail[:240]}") from exc
        raise RuntimeError(f"SerpAPI 请求失败（HTTP {exc.code}）: {detail[:240]}") from exc
    except URLError as exc:
        raise ConnectionError(f"SerpAPI 网络错误: {exc}") from exc

    try:
        payload = json.loads(body)
    except Exception as exc:
        raise RuntimeError(f"SerpAPI 返回非 JSON 内容: {body[:240]}") from exc

    if not isinstance(payload, dict):
        raise RuntimeError("SerpAPI 返回格式异常：不是 JSON object")

    api_error = _clean_text(payload.get("error"), limit=280)
    if api_error:
        raise RuntimeError(f"SerpAPI 返回错误: {api_error}")

    items = _normalize_organic_results(payload, top_k)
    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    normalized = {
        "schema_version": "v1",
        "provider": "serpapi",
        "query": query_text,
        "engine": engine_text,
        "top_k": top_k,
        "items": items,
        "total": len(items),
        "elapsed_ms": elapsed_ms,
        "from_cache": False,
    }

    if cache_file is not None:
        try:
            _write_cache(cache_file, normalized)
        except Exception:
            # 缓存失败不影响主流程。
            pass

    logger.event(
        "execution.serp_search.end",
        status="ok",
        component="execution",
        provider="serpapi",
        from_cache=False,
        total=len(items),
        duration_ms=elapsed_ms,
    )
    return normalized
