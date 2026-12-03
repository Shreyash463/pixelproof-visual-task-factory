"""Strict response parsing (with safe fallback) and deterministic scoring."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from pixelproof.constants import AnswerType
from pixelproof.models import Task


@dataclass(frozen=True)
class ScoreOutcome:
    """Parsed answer and grading verdict."""

    parsed_answer: str | float | bool | None
    parse_failed: bool
    is_correct: bool


def _extract_json_answer(raw_text: str) -> object | None:
    text = raw_text.strip()
    if not text:
        return None
    # Strip markdown fences if present
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.DOTALL | re.IGNORECASE)
    if fenced:
        text = fenced.group(1)
    try:
        data = json.loads(text)
        if isinstance(data, dict) and "answer" in data:
            return data["answer"]
    except json.JSONDecodeError:
        pass
    # Find embedded JSON object
    brace = re.search(r"\{[^{}]*\"answer\"\s*:\s*[^}]+\}", text, flags=re.DOTALL)
    if brace:
        try:
            data = json.loads(brace.group(0))
            if isinstance(data, dict) and "answer" in data:
                return data["answer"]
        except json.JSONDecodeError:
            pass
    return None


def _normalize_text(val: str) -> str:
    return re.sub(r"\s+", " ", val.strip().lower()).strip(".,;:\"'`")


def _parse_numeric(val: object, raw_text: str) -> float | None:
    if isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, str):
        cleaned = val.replace(",", "").strip()
        m = re.search(r"[-+]?\d+(?:\.\d+)?", cleaned)
        if m:
            return float(m.group(0))
    # Fallback from raw text
    m = re.search(r"[-+]?\d+(?:\.\d+)?", raw_text.replace(",", ""))
    return float(m.group(0)) if m else None


def _parse_boolean(val: object, raw_text: str) -> bool | None:
    if isinstance(val, bool):
        return val
    candidate = str(val).strip().lower() if val is not None else raw_text.strip().lower()
    if re.search(r"\b(true|yes)\b", candidate):
        return True
    if re.search(r"\b(false|no)\b", candidate):
        return False
    return None


def _parse_mc_letter(val: object, raw_text: str, task: Task) -> str | None:
    if isinstance(val, str):
        s = val.strip().upper()
        if s in {"A", "B", "C", "D"}:
            return s
        m = re.match(r"^([A-D])(?:[.)\s]|$)", s)
        if m:
            return m.group(1)
        # Match choice text if model returned the text instead of letter
        norm_s = _normalize_text(val)
        for ch in task.choices:
            if _normalize_text(ch.text) == norm_s:
                return ch.label
    m = re.search(r"\b([A-D])\b", raw_text.upper())
    return m.group(1) if m else None


def _parse_categorical(val: object, raw_text: str, task: Task) -> str | None:
    candidate = str(val).strip() if val is not None else raw_text.strip()
    if not candidate:
        return None
    norm_cand = _normalize_text(candidate)
    # Exact normalized match against known categories/series or reference answer
    pool = list(task.spec.categories) + [s.name for s in task.spec.series] + [str(task.reference_answer)]
    for item in pool:
        if _normalize_text(item) == norm_cand:
            return item
    # Substring match if unique
    hits = [item for item in pool if _normalize_text(item) in norm_cand]
    if len(set(hits)) == 1:
        return hits[0]
    return candidate


def parse_and_score(raw_text: str, task: Task) -> ScoreOutcome:
    """Parse model output into task.answer_type and grade against task.reference_answer."""
    if not raw_text or not raw_text.strip():
        return ScoreOutcome(parsed_answer=None, parse_failed=True, is_correct=False)

    extracted = _extract_json_answer(raw_text)

    if task.answer_type == AnswerType.NUMERIC:
        num = _parse_numeric(extracted, raw_text)
        if num is None:
            return ScoreOutcome(parsed_answer=None, parse_failed=True, is_correct=False)
        tol = float(task.tolerance or 0.0)
        ref = float(task.reference_answer)
        return ScoreOutcome(parsed_answer=round(num, 4), parse_failed=False, is_correct=abs(num - ref) <= tol + 1e-6)

    if task.answer_type == AnswerType.BOOLEAN:
        bval = _parse_boolean(extracted, raw_text)
        if bval is None:
            return ScoreOutcome(parsed_answer=None, parse_failed=True, is_correct=False)
        return ScoreOutcome(parsed_answer=bval, parse_failed=False, is_correct=bval is bool(task.reference_answer))

    if task.answer_type == AnswerType.MULTIPLE_CHOICE:
        letter = _parse_mc_letter(extracted, raw_text, task)
        if letter is None:
            return ScoreOutcome(parsed_answer=None, parse_failed=True, is_correct=False)
        return ScoreOutcome(
            parsed_answer=letter,
            parse_failed=False,
            is_correct=letter == str(task.reference_answer).strip().upper(),
        )

    # CATEGORICAL
    cat = _parse_categorical(extracted, raw_text, task)
    if cat is None:
        return ScoreOutcome(parsed_answer=None, parse_failed=True, is_correct=False)
    is_ok = _normalize_text(cat) == _normalize_text(str(task.reference_answer))
    return ScoreOutcome(parsed_answer=cat, parse_failed=False, is_correct=is_ok)
