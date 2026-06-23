from __future__ import annotations

import json
from pathlib import Path

from benchmark.utils import (
    build_run_id,
    difficulty_from_raw,
    ensure_callable_entrypoint,
    load_jsonl,
    normalize_code_text,
    read_json,
    topic_tags_from_raw,
    utc_now_iso,
    write_json,
)


# --- read_json / write_json roundtrip ---

def test_write_read_json_roundtrip(tmp_path: Path) -> None:
    path = tmp_path / "test.json"
    data = {"key": "值", "nested": [1, 2, 3]}
    write_json(path, data)
    loaded = read_json(path)
    assert loaded == data


def test_write_json_creates_dirs(tmp_path: Path) -> None:
    path = tmp_path / "sub" / "dir" / "test.json"
    write_json(path, {"ok": True})
    assert path.exists()
    assert read_json(path) == {"ok": True}


def test_read_json_missing_file_raises(tmp_path: Path) -> None:
    import pytest
    with pytest.raises(Exception):
        read_json(tmp_path / "nonexistent.json")


# --- load_jsonl ---

def test_load_jsonl_valid(tmp_path: Path) -> None:
    path = tmp_path / "log.jsonl"
    path.write_text('{"a": 1}\n{"b": 2}\n\n', encoding="utf-8")
    rows = load_jsonl(path)
    assert len(rows) == 2
    assert rows[0] == {"a": 1}
    assert rows[1] == {"b": 2}


def test_load_jsonl_missing_file(tmp_path: Path) -> None:
    assert load_jsonl(tmp_path / "nonexistent.jsonl") == []


def test_load_jsonl_malformed_lines(tmp_path: Path) -> None:
    path = tmp_path / "log.jsonl"
    path.write_text('{"ok": true}\nnot json\n{"ok": false}\n', encoding="utf-8")
    rows = load_jsonl(path)
    assert len(rows) == 2


# --- build_run_id ---

def test_build_run_id_format() -> None:
    rid = build_run_id("baseline", "two-sum")
    assert rid.startswith("baseline_")
    assert rid.endswith("_two-sum")


def test_build_run_id_sanitizes() -> None:
    rid = build_run_id("my prefix", "my slug")
    assert " " not in rid


# --- utc_now_iso ---

def test_utc_now_iso_format() -> None:
    ts = utc_now_iso()
    assert "T" in ts
    assert "+" in ts or "Z" in ts


# --- normalize_code_text ---

def test_normalize_code_text_strips_fences() -> None:
    raw = "```python\ndef solve():\n    return 1\n```"
    result = normalize_code_text(raw)
    assert "def solve()" in result
    assert "```" not in result


def test_normalize_code_text_empty() -> None:
    assert normalize_code_text("") == ""
    assert normalize_code_text(None) == ""


def test_normalize_code_text_plain_code() -> None:
    code = "def solve(nums):\n    return sorted(nums)\n"
    assert normalize_code_text(code) == code.strip()


# --- ensure_callable_entrypoint ---

def test_ensure_callable_entrypoint_already_has_function() -> None:
    code = "def two_sum(nums, target):\n    return [0, 1]\n"
    result = ensure_callable_entrypoint(code, "two_sum")
    assert "def two_sum(nums, target):" in result
    assert "return [0, 1]" in result


def test_ensure_callable_entrypoint_wraps_solution_class() -> None:
    code = "class Solution:\n    def two_sum(self, nums, target):\n        return [0, 1]\n"
    result = ensure_callable_entrypoint(code, "two_sum")
    assert "def two_sum" in result
    assert "Solution().two_sum" in result


# --- topic_tags_from_raw / difficulty_from_raw ---

def test_topic_tags_from_raw_dict_tags() -> None:
    raw = {"metadata": {"topic_tags": [{"name": "Hash Table"}, {"name": "Array"}]}}
    assert topic_tags_from_raw(raw) == ["Hash Table", "Array"]


def test_topic_tags_from_raw_string_tags() -> None:
    raw = {"metadata": {"topic_tags": ["Hash Table", "Array"]}}
    assert topic_tags_from_raw(raw) == ["Hash Table", "Array"]


def test_topic_tags_from_raw_no_metadata() -> None:
    assert topic_tags_from_raw({}) == []


def test_difficulty_from_raw() -> None:
    raw = {"metadata": {"difficulty": "Easy"}}
    assert difficulty_from_raw(raw) == "Easy"


def test_difficulty_from_raw_no_metadata() -> None:
    assert difficulty_from_raw({}) == ""
