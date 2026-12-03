"""Abstract ModelAdapter interface and RawResponse model."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class RawResponse:
    """Raw output from a model evaluation call."""

    text: str
    latency_ms: float
    error: str | None = None
    quota_exhausted: bool = False


class ModelAdapter(ABC):
    """Unified interface for vision-capable and text-only model evaluation."""

    model_name: str

    @abstractmethod
    def answer(self, image_bytes: bytes | None, prompt: str) -> RawResponse:
        """Send an evaluation prompt (with optional PNG image bytes) and return RawResponse."""
