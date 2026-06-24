from __future__ import annotations

from pydantic import ValidationError

from ..model import SolutionDraft
from .errors import ProtocolValidationError
from .versioning import coerce_schema_version


def parse_solver_response(response: dict, solver_profile: str) -> SolutionDraft:
    _ = coerce_schema_version(response)
    try:
        draft = SolutionDraft.model_validate(response)
    except ValidationError as exc:
        raise ProtocolValidationError(f"SolverAgent 响应格式错误: {exc}") from exc
    return draft.model_copy(update={"solver_profile": solver_profile})
