from __future__ import annotations

from pathlib import Path

import pytest

from activity_log.utils import normalize_log_level, sanitize_text_snapshot, strip_none, to_jsonable


# --- normalize_log_level ---

@pytest.mark.parametrize("input_val,expected", [
    ("INFO", "INFO"),
    ("DEBUG", "DEBUG"),
    ("WARNING", "WARNING"),
    ("ERROR", "ERROR"),
    ("WARN", "WARNING"),
    ("info", "INFO"),
    ("Error", "ERROR"),
    ("INVALID", "INFO"),
    ("", "INFO"),
    (None, "INFO"),
])
def test_normalize_log_level(input_val, expected) -> None:
    assert normalize_log_level(input_val) == expected


# --- sanitize_text_snapshot ---

@pytest.mark.parametrize("mode,expected_keys", [
    ("off", {"mode", "length"}),
    ("hash", {"mode", "length", "sha256"}),
    ("preview", {"mode", "length", "preview", "truncated"}),
])
def test_sanitize_modes(mode, expected_keys) -> None:
    result = sanitize_text_snapshot("hello world", mode=mode)
    assert result["mode"] == mode
    assert result["length"] == 11
    assert expected_keys.issubset(set(result.keys()))


def test_sanitize_preview_truncation() -> None:
    result = sanitize_text_snapshot("hello world", mode="preview", preview_chars=5)
    assert result["preview"] == "hello"
    assert result["truncated"] is True


def test_sanitize_preview_not_truncated() -> None:
    result = sanitize_text_snapshot("hi", mode="preview", preview_chars=100)
    assert result["truncated"] is False


def test_sanitize_invalid_mode_defaults_hash() -> None:
    result = sanitize_text_snapshot("test", mode="invalid")
    assert result["mode"] == "hash"


def test_sanitize_empty_text() -> None:
    result = sanitize_text_snapshot("", mode="hash")
    assert result["length"] == 0


# --- strip_none ---

@pytest.mark.parametrize("input_dict,expected", [
    ({"a": 1, "b": None, "c": "x"}, {"a": 1, "c": "x"}),
    ({}, {}),
    ({"a": None}, {}),
    ({"a": 1, "b": 2}, {"a": 1, "b": 2}),
])
def test_strip_none(input_dict, expected) -> None:
    assert strip_none(input_dict) == expected


# --- to_jsonable ---

@pytest.mark.parametrize("input_val,expected", [
    (None, None),
    ("hi", "hi"),
    (42, 42),
    (3.14, 3.14),
    (True, True),
])
def test_to_jsonable_primitives(input_val, expected) -> None:
    assert to_jsonable(input_val) == expected


def test_to_jsonable_path() -> None:
    assert to_jsonable(Path("/tmp/test")) == "/tmp/test"


def test_to_jsonable_dict() -> None:
    assert to_jsonable({"key": Path("/tmp")}) == {"key": "/tmp"}


def test_to_jsonable_list() -> None:
    assert to_jsonable([1, Path("/tmp"), "x"]) == [1, "/tmp", "x"]


def test_to_jsonable_set() -> None:
    result = to_jsonable({1, 2, 3})
    assert isinstance(result, list)
    assert sorted(result) == [1, 2, 3]


def test_to_jsonable_tuple() -> None:
    assert to_jsonable((1, 2)) == [1, 2]


def test_to_jsonable_unknown_to_str() -> None:
    class Foo:
        def __str__(self):
            return "foo"
    assert to_jsonable(Foo()) == "foo"
