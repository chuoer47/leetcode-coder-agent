from __future__ import annotations

import itertools
import json
import random
from pathlib import Path
from typing import Any

from .duel_case_generator import generate_duel_cases
from .model import DuelCaseGenerationResult


def _canonical_payload(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _normalize_inputs(raw_inputs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for item in raw_inputs:
        if isinstance(item, dict):
            normalized.append(dict(item))
    return normalized


def _dedupe_jsonable(values: list[Any]) -> list[Any]:
    seen: set[str] = set()
    deduped: list[Any] = []
    for value in values:
        key = _canonical_payload(value)
        if key in seen:
            continue
        seen.add(key)
        deduped.append(value)
    return deduped


def _small_scalar_variants(value: Any) -> list[Any]:
    if isinstance(value, bool):
        return [False, True]
    if isinstance(value, int):
        items = [value, 0, 1, -1, 2, -2]
        if value not in {-2, -1, 0, 1, 2}:
            items.append(max(-3, min(3, value)))
        return _dedupe_jsonable(items)
    if isinstance(value, float):
        return _dedupe_jsonable([value, 0.0, 1.0, -1.0, 2.0])
    if isinstance(value, str):
        prefix = value[:2] if value else "a"
        items = [value, "", prefix, prefix[::-1]]
        if value:
            items.append(value[::-1])
        return _dedupe_jsonable(items)
    return [value]


def _pair_item_variants(items: list[list[int] | tuple[int, int]]) -> list[list[int]]:
    normalized: list[list[int]] = []
    xs: list[int] = []
    ys: list[int] = []
    for item in items[:4]:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            continue
        x, y = item
        if not isinstance(x, int) or not isinstance(y, int):
            continue
        normalized.append([x, y])
        xs.append(x)
        ys.append(y)

    if not normalized:
        return []

    x_pool = _dedupe_jsonable(xs + [0, 1, -1, 2])
    y_pool = _dedupe_jsonable(ys + [0, 1, -1, 2])

    variants: list[list[int]] = list(normalized)
    for x in x_pool[:3]:
        for y in y_pool[:3]:
            variants.append([int(x), int(y)])
    variants.extend([[0, 0], [1, 0], [0, 1]])
    return _dedupe_jsonable(variants)[:8]


def _small_value_variants(value: Any, depth: int = 0) -> list[Any]:
    if depth >= 2:
        return [value]

    if isinstance(value, (bool, int, float, str)):
        return _small_scalar_variants(value)

    if isinstance(value, list):
        if not value:
            return [[]]

        variants: list[Any] = [
            list(value[:1]),
            list(value[: min(2, len(value))]),
            list(reversed(value[: min(3, len(value))])),
        ]

        if all(isinstance(item, (bool, int, float, str)) for item in value):
            scalar_pool: list[Any] = []
            for item in value[:3]:
                scalar_pool.extend(_small_scalar_variants(item))
            scalar_pool = _dedupe_jsonable(scalar_pool)[:4]
            if scalar_pool:
                variants.append([scalar_pool[0]])
                variants.append(scalar_pool[: min(2, len(scalar_pool))])
                if len(scalar_pool) >= 2:
                    variants.append([scalar_pool[0], scalar_pool[1], scalar_pool[0]])
        elif all(isinstance(item, (list, tuple)) for item in value):
            pair_variants = _pair_item_variants(value)
            if pair_variants:
                variants.extend([[item] for item in pair_variants[:3]])
                variants.append(pair_variants[: min(2, len(pair_variants))])
                variants.append(pair_variants[: min(3, len(pair_variants))])
                if len(pair_variants) >= 4:
                    variants.append(pair_variants[:4])
        else:
            head_variants = _small_value_variants(value[0], depth + 1)
            if head_variants:
                variants.append([head_variants[0]])

        return _dedupe_jsonable(variants)[:6]

    if isinstance(value, dict):
        keys = list(value.keys())
        variants: list[dict[str, Any]] = []
        field_variants = [_small_value_variants(value[key], depth + 1)[:3] for key in keys]
        for combo in itertools.product(*field_variants):
            variants.append({key: item for key, item in zip(keys, combo)})
            if len(variants) >= 6:
                break
        return _dedupe_jsonable(variants)[:6]

    return [value]


def _extreme_value_variants(value: Any) -> list[Any]:
    if isinstance(value, bool):
        return [False, True]
    if isinstance(value, int):
        return _dedupe_jsonable([value, 10**9, -(10**9), 10**6, -(10**6)])
    if isinstance(value, float):
        return _dedupe_jsonable([value, 1e9, -1e9, 1e6, -1e6])
    if isinstance(value, str):
        seed = value or "x"
        return _dedupe_jsonable([seed, seed * 4, "0", " " + seed, seed + " "])

    if isinstance(value, list):
        if not value:
            return [[]]

        if all(isinstance(item, (bool, int, float, str)) for item in value):
            seed = _small_scalar_variants(value[0])[0] if value else 0
            return _dedupe_jsonable(
                [
                    list(value[: min(8, len(value))]),
                    list(reversed(value[: min(6, len(value))])),
                    [seed for _ in range(max(1, min(6, len(value) * 2)))],
                    [seed, seed],
                ]
            )

        if all(isinstance(item, (list, tuple)) and len(item) == 2 for item in value):
            same_x = [[0, idx] for idx in range(4)]
            same_y = [[idx, 0] for idx in range(4)]
            bridge = [[0, 0], [0, 1], [1, 1], [2, 1], [2, 2]]
            sparse = [[-(10**9), -(10**9)], [0, 0], [10**9, 10**9]]
            diagonal = [[idx, idx] for idx in range(5)]
            return _dedupe_jsonable([same_x, same_y, bridge, sparse, diagonal])

        return _dedupe_jsonable([list(value[: min(6, len(value))]), list(reversed(value[: min(6, len(value))]))])

    if isinstance(value, dict):
        keys = list(value.keys())
        variants: list[dict[str, Any]] = []
        field_variants = [_extreme_value_variants(value[key])[:2] for key in keys]
        for combo in itertools.product(*field_variants):
            variants.append({key: item for key, item in zip(keys, combo)})
            if len(variants) >= 4:
                break
        return _dedupe_jsonable(variants)

    return [value]


def _build_structured_cases(
    base_inputs: list[dict[str, Any]],
    *,
    max_cases: int,
    variant_builder,
) -> list[dict[str, Any]]:
    if max_cases <= 0:
        return []

    cases: list[dict[str, Any]] = []
    for base in base_inputs:
        keys = list(base.keys())
        field_variants = [variant_builder(base[key])[:4] for key in keys]
        for combo in itertools.product(*field_variants):
            cases.append({key: item for key, item in zip(keys, combo)})
            if len(cases) >= max_cases:
                return _dedupe_jsonable(cases)[:max_cases]
    return _dedupe_jsonable(cases)[:max_cases]


def _matches_observed(candidate: Any, observed_values: list[Any]) -> bool:
    if not observed_values:
        return True

    sample = observed_values[0]

    if isinstance(sample, bool):
        return isinstance(candidate, bool)
    if isinstance(sample, int) and not isinstance(sample, bool):
        return isinstance(candidate, int) and not isinstance(candidate, bool)
    if isinstance(sample, float):
        return isinstance(candidate, (int, float)) and not isinstance(candidate, bool)
    if isinstance(sample, str):
        return isinstance(candidate, str)

    if isinstance(sample, dict):
        if not isinstance(candidate, dict):
            return False
        expected_keys = set(sample.keys())
        if set(candidate.keys()) != expected_keys:
            return False
        for key in expected_keys:
            nested_observed = [item[key] for item in observed_values if isinstance(item, dict) and key in item]
            if not _matches_observed(candidate[key], nested_observed):
                return False
        return True

    if isinstance(sample, list):
        if not isinstance(candidate, list):
            return False

        observed_items = [item for observed in observed_values if isinstance(observed, list) for item in observed]
        if observed_items:
            first_item = observed_items[0]
            if isinstance(first_item, (list, tuple)):
                expected_len = len(first_item)
                for item in candidate:
                    if not isinstance(item, list) or len(item) != expected_len:
                        return False
            for item in candidate:
                if not _matches_observed(item, observed_items):
                    return False

        if all(
            isinstance(observed, list) and len(observed) == len(_dedupe_jsonable(list(observed)))
            for observed in observed_values
        ):
            if len(candidate) != len(_dedupe_jsonable(list(candidate))):
                return False
        return True

    return True


def _is_case_valid(case_input: dict[str, Any], observed_inputs: list[dict[str, Any]]) -> bool:
    if not observed_inputs:
        return True
    if set(case_input.keys()) != set(observed_inputs[0].keys()):
        return False
    for key in case_input:
        observed_values = [item[key] for item in observed_inputs if key in item]
        if not _matches_observed(case_input[key], observed_values):
            return False
    return True


def build_duel_dataset(
    base_inputs: list[dict[str, Any]],
    *,
    max_cases: int = 200,
    mutations_per_case: int = 2,
    max_small_cases: int = 48,
    max_extreme_cases: int = 12,
    seed: int | None = None,
    include_original: bool = True,
    deduplicate: bool = True,
    extra_inputs: list[dict[str, Any]] | None = None,
    output_path: Path | str | None = None,
) -> DuelCaseGenerationResult:
    if max_cases <= 0:
        raise ValueError("max_cases 必须 > 0")

    clean_base = _normalize_inputs(base_inputs)
    if not clean_base:
        raise ValueError("至少需要一个 base_inputs")

    manual_extra = _normalize_inputs(extra_inputs or [])
    seed_value = int(seed) if seed is not None else random.SystemRandom().randint(1, 2**31 - 1)

    mutation_result = generate_duel_cases(
        base_inputs=clean_base,
        max_cases=max_cases,
        mutations_per_case=max(0, int(mutations_per_case)),
        seed=seed_value,
        include_original=False,
        deduplicate=False,
    )
    small_cases = _build_structured_cases(
        clean_base,
        max_cases=max(0, int(max_small_cases)),
        variant_builder=_small_value_variants,
    )
    extreme_cases = _build_structured_cases(
        clean_base,
        max_cases=max(0, int(max_extreme_cases)),
        variant_builder=_extreme_value_variants,
    )

    buckets: list[tuple[str, list[dict[str, Any]]]] = []
    if include_original:
        buckets.append(("base", clean_base))
    buckets.append(("mutation", mutation_result.cases))
    buckets.append(("small_range", small_cases))
    if manual_extra:
        buckets.append(("manual_extra", manual_extra))
    buckets.append(("extreme", extreme_cases))

    emitted: list[dict[str, Any]] = []
    artifact_rows: list[dict[str, Any]] = []
    category_counts: dict[str, int] = {}
    truncated = False
    seen: set[str] = set()

    for category, items in buckets:
        for item in items:
            if len(emitted) >= max_cases:
                truncated = True
                break
            if not _is_case_valid(item, clean_base):
                continue
            key = _canonical_payload(item)
            if deduplicate and key in seen:
                continue
            seen.add(key)
            emitted.append(item)
            category_counts[category] = category_counts.get(category, 0) + 1
            artifact_rows.append({"category": category, "input": item})
        if len(emitted) >= max_cases:
            break

    artifact_path_str = ""
    artifact_format = ""
    if output_path is not None:
        target = Path(output_path).expanduser()
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema_version": "v2",
            "seed": seed_value,
            "strategy": "duel_dataset_v1",
            "source_count": len(clean_base),
            "generated_count": len(emitted),
            "truncated": truncated,
            "categories": category_counts,
            "cases": artifact_rows,
        }
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        artifact_path_str = str(target)
        artifact_format = "json"

    return DuelCaseGenerationResult(
        cases=emitted,
        seed=seed_value,
        source_count=len(clean_base),
        generated_count=len(emitted),
        truncated=truncated,
        strategy="duel_dataset_v1",
        categories=category_counts,
        artifact_path=artifact_path_str,
        artifact_format=artifact_format,
    )
