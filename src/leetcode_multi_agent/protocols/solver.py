from __future__ import annotations

from ..models import SolutionDraft
from .errors import ProtocolValidationError
from .versioning import coerce_schema_version


def parse_solver_response(response: dict, solver_profile: str) -> SolutionDraft:
    _ = coerce_schema_version(response)
    draft = SolutionDraft(
        approach=str(response.get("approach", "")),
        time_complexity=str(response.get("time_complexity", "unknown")),
        space_complexity=str(response.get("space_complexity", "unknown")),
        code=str(response.get("code", "")),
        solver_profile=solver_profile,
    )
    if not draft.code.strip():
        raise ProtocolValidationError("SolverAgent 返回空代码")
    return draft
