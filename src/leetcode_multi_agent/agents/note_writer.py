from __future__ import annotations

from ..models import NoteResult, Problem, ReviewResult, RunResult
from ..prompts import NOTE_SYSTEM_PROMPT, build_note_user_prompt
from .base import BaseAgent


class NoteWriterAgent(BaseAgent):
    def write_note_result(self, problem: Problem, final_code: str, review: ReviewResult, final_run: RunResult) -> NoteResult:
        if self.is_stub:
            return self._write_stub(problem, review, final_run, final_code)

        response = self.backend.chat_json(
            system_prompt=NOTE_SYSTEM_PROMPT,
            user_prompt=build_note_user_prompt(problem, final_code, review, final_run),
            temperature=self.temperature,
            metadata={
                "agent": "note_writer",
                "operation": "write_note",
                "problem_slug": problem.slug,
            },
        )

        template_card = str(response.get("template_card", ""))
        reflection = str(response.get("reflection", ""))
        mistake_patterns = response.get("mistake_patterns", [])
        trigger_signals = response.get("trigger_signals", [])

        if not isinstance(mistake_patterns, list):
            mistake_patterns = [str(mistake_patterns)]
        if not isinstance(trigger_signals, list):
            trigger_signals = [str(trigger_signals)]

        markdown = self._render_markdown(
            problem=problem,
            template_card=template_card,
            reflection=reflection,
            mistake_patterns=[str(item) for item in mistake_patterns],
            trigger_signals=[str(item) for item in trigger_signals],
            review=review,
            final_run=final_run,
            final_code=final_code,
        )
        return NoteResult(
            markdown=markdown,
            template_card=template_card,
            reflection=reflection,
            mistake_patterns=[str(item) for item in mistake_patterns],
            trigger_signals=[str(item) for item in trigger_signals],
        )

    def write_note(self, problem: Problem, final_code: str, review: ReviewResult, final_run: RunResult) -> str:
        return self.write_note_result(problem, final_code, review, final_run).markdown

    def _write_stub(self, problem: Problem, review: ReviewResult, final_run: RunResult, final_code: str) -> NoteResult:
        template_card = "\n".join(
            [
                f"- 函数签名：`{problem.signature}`",
                "- 核心套路：先识别数据结构，再建立不变量。",
                "- 复杂度目标：优先 O(n) 或 O(log n)。",
            ]
        )
        reflection = "\n".join(
            [
                "- 有效策略：先保证正确性，再优化复杂度。",
                "- 待改进点：提交前增加边界与异常输入测试。",
            ]
        )
        if review.issues:
            mistake_patterns = [*review.issues]
        else:
            mistake_patterns = ["当前样例下未发现明显错误模式"]
        trigger_signals = [
            "看到有序数组时，优先考虑二分或双指针",
            "看到括号配对时，优先考虑栈",
            "看到两数求和时，优先考虑哈希表",
        ]

        markdown = self._render_markdown(
            problem=problem,
            template_card=template_card,
            reflection=reflection,
            mistake_patterns=mistake_patterns,
            trigger_signals=trigger_signals,
            review=review,
            final_run=final_run,
            final_code=final_code,
        )
        return NoteResult(
            markdown=markdown,
            template_card=template_card,
            reflection=reflection,
            mistake_patterns=mistake_patterns,
            trigger_signals=trigger_signals,
        )

    def _render_markdown(
        self,
        problem: Problem,
        template_card: str,
        reflection: str,
        mistake_patterns: list[str],
        trigger_signals: list[str],
        review: ReviewResult,
        final_run: RunResult,
        final_code: str,
    ) -> str:
        status = "通过" if final_run.all_passed else "未通过"
        lines = [
            f"# {problem.title} ({problem.slug})",
            "",
            "## 本次结果",
            f"- 状态：{status}",
            f"- 通过数：{final_run.passed_count}/{final_run.total}",
            f"- 审查风险：{review.risk_level} ({review.risk_score:.1f})",
            "",
            "## 模板卡片",
            template_card,
            "",
            "## 复盘",
            reflection,
            "",
            "## 典型错误模式",
        ]
        for item in mistake_patterns:
            lines.append(f"- {item}")

        lines.append("")
        lines.append("## 触发信号")
        for item in trigger_signals:
            lines.append(f"- {item}")

        lines.extend(
            [
                "",
                "## 最终代码",
                "```python",
                final_code.strip(),
                "```",
            ]
        )
        return "\n".join(lines)
