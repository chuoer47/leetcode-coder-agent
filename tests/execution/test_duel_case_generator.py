from __future__ import annotations

from execution.duel_case_generator import generate_duel_cases


def test_generate_duel_cases_respects_max_cases_and_seed() -> None:
    base_inputs = [
        {"nums": [2, 7, 11, 15], "target": 9},
        {"nums": [3, 2, 4], "target": 6},
    ]

    result = generate_duel_cases(
        base_inputs=base_inputs,
        max_cases=5,
        mutations_per_case=3,
        seed=7,
    )

    assert result.seed == 7
    assert result.generated_count <= 5
    assert len(result.cases) == result.generated_count
    assert result.source_count == 2
    assert any(item in result.cases for item in base_inputs)


def test_generate_duel_cases_can_disable_original_and_deduplicate() -> None:
    base_inputs = [{"x": 1}, {"x": 1}]

    result = generate_duel_cases(
        base_inputs=base_inputs,
        max_cases=10,
        mutations_per_case=1,
        include_original=False,
        deduplicate=True,
        seed=13,
    )

    assert result.source_count == 2
    assert result.generated_count >= 1
    assert all(item != {"x": 1} for item in result.cases)
