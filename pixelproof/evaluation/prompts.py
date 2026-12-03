"""Versioned evaluation prompts shared across all evaluated models."""

from __future__ import annotations

from pixelproof.constants import PROMPT_VERSION, AnswerType
from pixelproof.models import Task


def build_evaluation_prompt(task: Task, include_image: bool = True) -> str:
    """Build the fixed, versioned evaluation prompt with strict JSON output instructions."""
    lines = [
        f"Prompt Version: {PROMPT_VERSION}",
        "You are an expert data analyst.",
    ]
    if include_image:
        lines.append(
            "Carefully inspect the provided chart image and answer the question strictly from the plotted visual data."
        )
    else:
        lines.append(
            "No chart image is provided. Answer the question as best you can using only the text below."
        )

    lines.append("")
    lines.append(f"Question: {task.question}")

    if task.choices:
        lines.append("Choices:")
        for ch in task.choices:
            lines.append(f"{ch.label}. {ch.text}")

    lines.append("")
    if task.answer_type == AnswerType.NUMERIC:
        format_rule = 'Return a JSON object: {"answer": <number>, "brief_reason": "<1 sentence>"}. Use a plain numeric value without units.'
    elif task.answer_type == AnswerType.MULTIPLE_CHOICE:
        format_rule = 'Return a JSON object: {"answer": "<A|B|C|D>", "brief_reason": "<1 sentence>"}. Use ONLY the single uppercase letter A, B, C, or D.'
    elif task.answer_type == AnswerType.BOOLEAN:
        format_rule = 'Return a JSON object: {"answer": <true|false>, "brief_reason": "<1 sentence>"}. Use a JSON boolean true or false.'
    else:
        cats_hint = ", ".join(task.spec.categories) if task.spec.categories else ", ".join(s.name for s in task.spec.series)
        format_rule = (
            'Return a JSON object: {"answer": "<exact category or label>", "brief_reason": "<1 sentence>"}. '
            f"Valid labels include: {cats_hint}."
        )

    lines.append(format_rule)
    return "\n".join(lines)
