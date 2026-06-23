"""code_runner 和 duel_runner 共享的 harness 工具函数。

这些函数以字符串形式嵌入到 subprocess 执行的 harness 脚本中。
"""

HARNESS_COMMON = '''
import contextlib
import io
import json
import sys
import traceback
import typing


def make_json_safe(value):
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if isinstance(value, tuple):
        return [make_json_safe(v) for v in value]
    if isinstance(value, list):
        return [make_json_safe(v) for v in value]
    if isinstance(value, set):
        return sorted([make_json_safe(v) for v in value], key=lambda x: repr(x))
    if isinstance(value, dict):
        return {str(k): make_json_safe(v) for k, v in value.items()}
    return repr(value)


def normalize(value):
    if isinstance(value, tuple):
        return [normalize(v) for v in value]
    if isinstance(value, list):
        return [normalize(v) for v in value]
    if isinstance(value, dict):
        return {k: normalize(v) for k, v in value.items()}
    return value


def seed_namespace():
    namespace = {"__builtins__": __builtins__, "typing": typing}
    for name in (
        "Any",
        "Callable",
        "Dict",
        "FrozenSet",
        "Iterable",
        "Iterator",
        "List",
        "Literal",
        "Mapping",
        "MutableMapping",
        "MutableSequence",
        "MutableSet",
        "Optional",
        "Sequence",
        "Set",
        "Tuple",
        "Union",
    ):
        value = getattr(typing, name, None)
        if value is not None:
            namespace[name] = value
    return namespace
'''.strip()
