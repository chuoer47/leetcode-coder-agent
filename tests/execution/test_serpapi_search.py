from __future__ import annotations

import json
from pathlib import Path

import pytest

from execution.search_tools import serpapi_search


class _DummyResponse:
    def __init__(self, payload: dict):
        self._data = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    def read(self) -> bytes:
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False



def test_search_serpapi_returns_normalized_payload(monkeypatch, tmp_path: Path) -> None:
    calls: list[str] = []

    def fake_urlopen(request, timeout: float = 0):
        _ = timeout
        calls.append(str(getattr(request, "full_url", "")))
        return _DummyResponse(
            {
                "organic_results": [
                    {
                        "position": 1,
                        "title": "LeetCode Two Sum",
                        "link": "https://leetcode.com/problems/two-sum/",
                        "snippet": "Use hash map.",
                        "date": "2024-01-01",
                    }
                ]
            }
        )

    monkeypatch.setattr(serpapi_search, "urlopen", fake_urlopen)

    result = serpapi_search.search_serpapi(
        query="two sum hash map",
        api_key="fake-key",
        top_k=3,
        timeout_seconds=3.0,
        cache_dir=tmp_path / "cache",
        cache_ttl_seconds=1800,
        enable_cache=True,
    )

    assert result["schema_version"] == "v1"
    assert result["provider"] == "serpapi"
    assert result["query"] == "two sum hash map"
    assert result["total"] == 1
    assert result["from_cache"] is False
    assert result["items"][0]["title"] == "LeetCode Two Sum"
    assert result["items"][0]["url"] == "https://leetcode.com/problems/two-sum/"
    assert len(calls) == 1

    second = serpapi_search.search_serpapi(
        query="two sum hash map",
        api_key="fake-key",
        top_k=3,
        timeout_seconds=3.0,
        cache_dir=tmp_path / "cache",
        cache_ttl_seconds=1800,
        enable_cache=True,
    )
    assert second["from_cache"] is True
    assert len(calls) == 1



def test_search_serpapi_raises_on_api_error(monkeypatch) -> None:
    def fake_urlopen(_request, timeout: float = 0):
        _ = timeout
        return _DummyResponse({"error": "Invalid API key"})

    monkeypatch.setattr(serpapi_search, "urlopen", fake_urlopen)

    with pytest.raises(RuntimeError):
        serpapi_search.search_serpapi(
            query="two sum",
            api_key="invalid",
            enable_cache=False,
        )



def test_search_serpapi_requires_query_and_key() -> None:
    with pytest.raises(ValueError):
        serpapi_search.search_serpapi(query="", api_key="x")

    with pytest.raises(ValueError):
        serpapi_search.search_serpapi(query="abc", api_key="")
