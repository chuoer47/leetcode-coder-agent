from leetcode_multi_agent import models


def test_models_reexport_keeps_legacy_import_path() -> None:
    assert models.TestCase.__name__ == "TestCase"
    assert models.Problem.__name__ == "Problem"
    assert models.CandidateResult.__name__ == "CandidateResult"
