from __future__ import annotations

import json

from execution.duel_dataset_builder import build_duel_dataset


def test_build_duel_dataset_generates_small_and_extreme_cases(tmp_path) -> None:
    artifact = tmp_path / "duel" / "dataset.json"
    result = build_duel_dataset(
        base_inputs=[
            {"points": [[1, 1], [1, 2], [2, 2]]},
        ],
        max_cases=16,
        max_small_cases=8,
        max_extreme_cases=4,
        seed=23,
        extra_inputs=[{"points": [[0, 0]]}],
        output_path=artifact,
    )

    assert result.seed == 23
    assert result.generated_count >= 4
    assert result.categories is not None
    assert result.categories.get("small_range", 0) >= 1
    assert result.categories.get("extreme", 0) >= 1
    assert result.artifact_path == str(artifact)
    assert artifact.exists()
    assert all(len(point) == 2 for case in result.cases for point in case["points"])
    assert all(len(case["points"]) == len({tuple(point) for point in case["points"]}) for case in result.cases)

    payload = json.loads(artifact.read_text(encoding="utf-8"))
    assert payload["schema_version"] == "v2"
    assert len(payload["cases"]) == result.generated_count
