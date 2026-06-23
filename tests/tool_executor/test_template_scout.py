from __future__ import annotations

from tool_executor.template_scout import template_retrieve_search


def test_template_retrieve_search_finds_matching_templates() -> None:
    result = template_retrieve_search("prefix sum")
    assert result["templates"], "should find at least one prefix sum template"
    assert result["message"].startswith("匹配模板:")


def test_template_retrieve_search_returns_empty_for_no_match() -> None:
    result = template_retrieve_search("zzzznonexistent_zzz_keyword")
    assert result["templates"] == []
    assert result["message"] == ""


def test_template_retrieve_search_returns_empty_for_blank_query() -> None:
    assert template_retrieve_search("") == {"templates": [], "message": ""}
    assert template_retrieve_search("   ") == {"templates": [], "message": ""}


def test_template_retrieve_search_respects_top_k() -> None:
    result = template_retrieve_search("dp", top_k=2)
    assert len(result["templates"]) <= 2
