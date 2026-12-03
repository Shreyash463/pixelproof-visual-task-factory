"""Deterministic mock adapter for offline tests and CI."""

from __future__ import annotations

import hashlib
import json
import re

from pixelproof.evaluation.adapters.base import ModelAdapter, RawResponse


class MockAdapter(ModelAdapter):
    """Deterministic offline model adapter simulating realistic multimodal vs text-only behavior."""

    def __init__(self, model_name: str = "mock-flash-lite", accuracy_bias: float = 0.78) -> None:
        self.model_name = model_name
        self.accuracy_bias = accuracy_bias

    def answer(self, image_bytes: bytes | None, prompt: str) -> RawResponse:
        digest = hashlib.sha256(f"{self.model_name}:{prompt}".encode()).hexdigest()
        roll = int(digest[:4], 16) / 65535.0

        # Extract multiple choice options if present
        choices = re.findall(r"^([A-D])\.\s+(.+)$", prompt, flags=re.MULTILINE)
        if image_bytes is None:
            # Text-only mode: guesses A/B/C/D or true/false or a plausible small number
            if choices:
                letter = choices[int(digest[4:6], 16) % len(choices)][0]
                return RawResponse(
                    text=json.dumps({"answer": letter, "brief_reason": "Text-only guess."}),
                    latency_ms=12.0,
                )
            if "true or false" in prompt.lower() or "answer true or false" in prompt.lower():
                ans = bool(int(digest[4:6], 16) % 2)
                return RawResponse(
                    text=json.dumps({"answer": ans, "brief_reason": "Text-only guess."}),
                    latency_ms=12.0,
                )
            return RawResponse(
                text=json.dumps({"answer": 50, "brief_reason": "No image provided."}),
                latency_ms=12.0,
            )

        # Image mode: deterministic synthetic response
        if choices:
            idx = 0 if roll < self.accuracy_bias else (int(digest[6:8], 16) % len(choices))
            return RawResponse(
                text=json.dumps({"answer": choices[idx][0], "brief_reason": "Read from chart."}),
                latency_ms=45.0,
            )
        if "true or false" in prompt.lower() or "strictly higher" in prompt.lower() or "does " in prompt.lower():
            return RawResponse(
                text=json.dumps({"answer": roll < 0.65, "brief_reason": "Compared chart bars."}),
                latency_ms=42.0,
            )
        val = round(20.0 + (int(digest[8:12], 16) % 250), 1)
        return RawResponse(
            text=json.dumps({"answer": val, "brief_reason": "Estimated from axis."}),
            latency_ms=48.0,
        )
