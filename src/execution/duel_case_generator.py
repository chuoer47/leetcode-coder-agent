from __future__ import annotations

import json
import random
from typing import Any

from .model import DuelCaseGenerationResult


def _canonical_payload(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _mutate_scalar(value: Any, rng: random.Random) -> Any:
    if isinstance(value, bool):
        return not value

    if isinstance(value, int):
        options = [value + 1, value - 1, -value, value * 2, 0]
        return options[rng.randrange(len(options))]

    if isinstance(value, float):
        options = [value + 1.0, value - 1.0, -value, 0.0]
        return options[rng.randrange(len(options))]

    if isinstance(value, str):
        if not value:
            return "a"
        options = [
            value[::-1],
            value + value[:1],
            value[: max(0, len(value) - 1)],
            value + " ",
            " " + value,
        ]
        return options[rng.randrange(len(options))]

    return value


def _mutate_value(value: Any, rng: random.Random, depth: int = 0) -> Any:
    if depth >= 3:
        return value

    if isinstance(value, (bool, int, float, str)):
        return _mutate_scalar(value, rng)

    if isinstance(value, list):
        if not value:
            return [0]
        op = rng.randrange(3)
        if op == 0:
            idx = rng.randrange(len(value))
            clone = list(value)
            clone[idx] = _mutate_value(clone[idx], rng, depth + 1)
            return clone
        if op == 1:
            return list(reversed(value))
        return value + [value[-1]]

    if isinstance(value, tuple):
        return _mutate_value(list(value), rng, depth + 1)

    if isinstance(value, dict):
        if not value:
            return {}
        clone = dict(value)
        key = rng.choice(list(clone.keys()))
        clone[key] = _mutate_value(clone[key], rng, depth + 1)
        return clone

    return value


def _mutate_input_case(case_input: dict[str, Any], rng: random.Random) -> dict[str, Any]:
    if not case_input:
        return {}

    mutated = dict(case_input)
    key = rng.choice(list(mutated.keys()))
    mutated[key] = _mutate_value(mutated[key], rng, depth=0)

    if mutated == case_input:
        mutated[key] = _mutate_scalar(mutated[key], rng)
    return mutated


def _normalize_inputs(raw_inputs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for item in raw_inputs:
        if isinstance(item, dict):
            normalized.append(dict(item))
    return normalized


def generate_duel_cases(
    base_inputs: list[dict[str, Any]],
    *,
    max_cases: int = 200,
    mutations_per_case: int = 2,
    seed: int | None = None,
    include_original: bool = True,
    deduplicate: bool = True,
    extra_inputs: list[dict[str, Any]] | None = None,
) -> DuelCaseGenerationResult:
    if max_cases <= 0:
        raise ValueError("max_cases 必须 > 0")
    if mutations_per_case < 0:
        raise ValueError("mutations_per_case 必须 >= 0")

    clean_base = _normalize_inputs(base_inputs)
    clean_extra = _normalize_inputs(extra_inputs or [])

    seed_value = int(seed) if seed is not None else random.SystemRandom().randint(1, 2**31 - 1)
    rng = random.Random(seed_value)

    candidates: list[dict[str, Any]] = []
    truncated = False

    def _append(case_input: dict[str, Any]) -> bool:
        nonlocal truncated
        if len(candidates) >= max_cases:
            truncated = True
            return False
        candidates.append(case_input)
        return True

    if include_original:
        for item in clean_base:
            if not _append(item):
                break

    if len(candidates) < max_cases:
        for item in clean_base:
            for _ in range(mutations_per_case):
                if not _append(_mutate_input_case(item, rng)):
                    break
            if len(candidates) >= max_cases:
                break

    if len(candidates) < max_cases:
        for item in clean_extra:
            if not _append(item):
                break

    if deduplicate:
        seen: set[str] = set()
        deduped: list[dict[str, Any]] = []
        for item in candidates:
            key = _canonical_payload(item)
            if key in seen:
                continue
            seen.add(key)
            deduped.append(item)
        candidates = deduped[:max_cases]
        if len(deduped) > max_cases:
            truncated = True

    return DuelCaseGenerationResult(
        cases=candidates,
        seed=seed_value,
        source_count=len(clean_base),
        generated_count=len(candidates),
        truncated=truncated,
        strategy="mutate_v1",
    )
