"""Validation check ensuring category and series names do not clash with swatch colors."""

from __future__ import annotations

import re

from pixelproof.models import ChartSpec, VerificationCheckResult

FORBIDDEN_COLOR_WORDS: tuple[str, ...] = (
    "yellow",
    "blue",
    "purple",
    "aqua",
    "green",
    "red",
    "orange",
    "magenta",
    "pink",
    "violet",
    "silver",
    "gold",
    "cyan",
    "emerald",
    "amber",
    "indigo",
    "teal",
    "black",
    "white",
    "grey",
    "gray",
    "brown",
)

_COLOR_WORD_PATTERN = re.compile(
    r"\b(" + "|".join(FORBIDDEN_COLOR_WORDS) + r")\b",
    flags=re.IGNORECASE,
)


def find_color_word_conflicts(spec: ChartSpec) -> list[str]:
    """Return any category or series names containing forbidden color words."""
    hits: list[str] = []
    for name in list(spec.categories) + [s.name for s in spec.series]:
        if _COLOR_WORD_PATTERN.search(name):
            hits.append(name)
    return hits


def check_name_color_consistency(spec: ChartSpec) -> VerificationCheckResult:
    """Verify category and series names contain no misleading color words."""
    conflicts = find_color_word_conflicts(spec)
    if conflicts:
        return VerificationCheckResult(
            passed=False,
            detail=f"Category/series names contain color words that may clash with swatches: {conflicts}",
            metrics={"conflicts": conflicts},
        )
    return VerificationCheckResult(
        passed=True,
        detail="All category and series names are color-neutral.",
        metrics={"conflicts": []},
    )
