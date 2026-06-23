from __future__ import annotations

from pathlib import Path

from activity_log.utils import normalize_log_level, sanitize_text_snapshot, strip_none, to_jsonable


# --- normalize_log_level ---

def test_normalize_log_level_valid() -> None:
    assert normalize_log_level("INFO") == "INFO"
    assert normalize_log_level("DEBUG") == "DEBUG"
    assert normalize_log_level("WARNING") == "WARNING"
    assert normalize_log_level("ERROR") == "ERROR"


def test_normalize_log_level_warn_alias() -> None:
    assert normalize_log_level("WARN") == "WARNING"


def test_normalize_log_level_case_insensitive() -> None:
    assert normalize_log_level("info") == "INFO"
    assert normalize_log_level("Error") == "ERROR"


def test_normalize_log_level_invalid_defaults_info() -> None:
    assert normalize_log_level("INVALID") == "INFO"
    assert normalize_log_level("") == "INFO"
    assert normalize_log_level(None) == "INFO"


# --- sanitize_text_snapshot ---

def test_sanitize_off_mode() -> None:
    result = sanitize_text_snapshot("hello world", mode="off")
    assert result["mode"] == "off"
    assert result["length"] == 11
    assert "sha256" not in result
    assert "preview" not in result


def test_sanitize_hash_mode() -> None:
    result = sanitize_text_snapshot("hello", mode="hash")
    assert result["mode"] == "hash"
    assert result["length"] == 5
    assert "sha256" in result
    assert len(result["sha256"]) == 64


def test_sanitize_preview_mode() -> None:
    result = sanitize_text_snapshot("hello world", mode="preview", preview_chars=5)
    assert result["mode"] == "preview"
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

def test_strip_none_removes_nones() -> None:
    assert strip_none({"a": 1, "b": None, "c": "x"}) == {"a": 1, "c": "x"}


def test_strip_none_empty() -> None:
    assert strip_none({}) == {}


def test_strip_none_all_none() -> None:
    assert strip_none({"a": None}) == {}


# --- to_jsonable ---

def test_to_jsonable_primitives() -> None:
    assert to_jsonable(None) is None
    assert to_jsonable("hi") == "hi"
    assert to_jsonable(42) == 42
    assert to_jsonable(3.14) == 3.14
    assert to_jsonable(True) is True


def test_to_jsonable_path() -> None:
    assert to_jsonable(Path("/tmp/test")) == "/tmp/test"


def test_to_jsonable_dict() -> None:
    result = to_jsonable({"key": Path("/tmp")})
    assert result == {"key": "/tmp"}


def test_to_jsonable_list() -> None:
    result = to_jsonable([1, Path("/tmp"), "x"])
    assert result == [1, "/tmp", "x"]


def test_to_jsonable_set() -> None:
    result = to_jsonable({1, 2, 3})
    assert isinstance(result, list)
    assert sorted(result) == [1, 2, 3]


def test_to_jsonable_tuple() -> None:
    result = to_jsonable((1, 2))
    assert result == [1, 2]


def test_to_jsonable_unknown_to_str() -> None:
    class Foo:
        def __str__(self):
            return "foo"
    assert to_jsonable(Foo()) == "foo"
