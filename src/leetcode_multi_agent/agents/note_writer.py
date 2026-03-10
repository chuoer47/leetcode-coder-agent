from __future__ import annotations

from ..models import Problem, ReviewResult, RunResult
from ..prompts import NOTE_SYSTEM_PROMPT, build_note_user_prompt
from .base import BaseAgent


class NoteWriterAgent(BaseAgent):
    def write_note(self, problem: Problem, final_code: str, review: ReviewResult, final_run: RunResult) -> str:
        if self.is_stub:
            return self._write_stub(problem, review, final_run, final_code)

        response = self.backend.chat_json(
            system_prompt=NOTE_SYSTEM_PROMPT,
            user_prompt=build_note_user_prompt(problem, final_code, review, final_run),
            temperature=self.temperature,
        )

        template_card = str(response.get("template_card", ""))
        reflection = str(response.get("reflection", ""))
        mistake_patterns = response.get("mistake_patterns", [])
        trigger_signals = response.get("trigger_signals", [])

        if not isinstance(mistake_patterns, list):
            mistake_patterns = [str(mistake_patterns)]
        if not isinstance(trigger_signals, list):
            trigger_signals = [str(trigger_signals)]

        lines = [
            f"# {problem.title} ({problem.slug})",
            "",
            "## Template Card",
            template_card,
            "",
            "## Reflection",
            reflection,
            "",
            "## Mistake Patterns",
        ]
        for item in mistake_patterns:
            lines.append(f"- {item}")

        lines.append("")
        lines.append("## Trigger Signals")
        for item in trigger_signals:
            lines.append(f"- {item}")

        return "\n".join(lines)

    def _write_stub(self, problem: Problem, review: ReviewResult, final_run: RunResult, final_code: str) -> str:
        status = "PASS" if final_run.all_passed else "FAIL"
        lines = [
            f"# {problem.title} ({problem.slug})",
            "",
            "## Result",
            f"- Status: {status}",
            f"- Passed: {final_run.passed_count}/{final_run.total}",
            "",
            "## Template Card",
            f"- Function Signature: `{problem.signature}`",
            "- Core Idea: Use a data structure and invariant that reduce brute force complexity.",
            "- Complexity Target: Prefer linear or logarithmic where possible.",
            "",
            "## Reflection",
            "- What worked: Solve first with clear invariants, then verify with edge cases.",
            "- What to improve: Add more adversarial tests before trusting the first draft.",
            "",
            "## Review Issues",
        ]
        if review.issues:
            for item in review.issues:
                lines.append(f"- {item}")
        else:
            lines.append("- No critical issues reported.")

        lines.extend(
            [
                "",
                "## Final Code",
                "```python",
                final_code.strip(),
                "```",
            ]
        )
        return "\n".join(lines)
