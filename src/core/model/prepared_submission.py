from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class PreparedSubmission:
    schema_version: str
    slug: str
    title: str
    question_id: str
    function_name: str
    lang: str
    output_dir: str
    source_solution_path: str
    source_summary_path: str
    typed_code: str
    typed_code_preview: str
    confirm_token: str
    submit_endpoint: str
    status_endpoint_template: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "slug": self.slug,
            "title": self.title,
            "question_id": self.question_id,
            "function_name": self.function_name,
            "lang": self.lang,
            "output_dir": self.output_dir,
            "source_solution_path": self.source_solution_path,
            "source_summary_path": self.source_summary_path,
            "typed_code": self.typed_code,
            "typed_code_preview": self.typed_code_preview,
            "confirm_token": self.confirm_token,
            "submit_endpoint": self.submit_endpoint,
            "status_endpoint_template": self.status_endpoint_template,
        }
