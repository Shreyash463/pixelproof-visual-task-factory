"""Gemini API adapter with runtime model discovery and rate-limit handling."""

from __future__ import annotations

import re
import time

from google import genai
from google.genai import types

from pixelproof.constants import DEFAULT_RPM_LIMIT
from pixelproof.evaluation.adapters.base import ModelAdapter, RawResponse
from pixelproof.evaluation.ratelimit import (
    TokenBucketLimiter,
    call_with_retry,
    is_daily_quota_error,
)

FALLBACK_PRIMARY_MODEL = "gemini-3.5-flash-lite"
FALLBACK_SECONDARY_MODEL = "gemini-3.8-flash"

_EXCLUDED_SUBSTRINGS = (
    "embedding",
    "tts",
    "-image",
    "omni",
    "nano-banana",
    "2.5",
    "2.0",
    "1.5",
    "1.0",
    "gemma",
)


def _version_sort_key(model_name: str) -> tuple[int, int, str]:
    m = re.search(r"gemini-(\d+)(?:\.(\d+))?", model_name)
    if not m:
        return (0, 0, model_name)
    major = int(m.group(1))
    minor = int(m.group(2) or 0)
    return (major, minor, model_name)


def discover_models(
    api_key: str | None,
    override: tuple[str, ...] = (),
) -> tuple[str, str]:
    """Discover the best current Flash-Lite (primary) and Flash (secondary) vision models."""
    if len(override) >= 2:
        return override[0], override[1]
    if len(override) == 1:
        return override[0], FALLBACK_SECONDARY_MODEL

    if not api_key:
        return FALLBACK_PRIMARY_MODEL, FALLBACK_SECONDARY_MODEL

    try:
        client = genai.Client(api_key=api_key)
        raw_models = list(client.models.list())
    except Exception:
        return FALLBACK_PRIMARY_MODEL, FALLBACK_SECONDARY_MODEL

    candidates: list[str] = []
    for m in raw_models:
        raw_name = getattr(m, "name", "")
        name = raw_name.removeprefix("models/")
        actions = getattr(m, "supported_actions", None) or getattr(m, "supported_generation_methods", None) or []
        if "gemini-" not in name.lower():
            continue
        if "generateContent" not in actions:
            continue
        if any(bad in name.lower() for bad in _EXCLUDED_SUBSTRINGS):
            continue
        candidates.append(name)

    flash_lites = sorted([c for c in candidates if "flash-lite" in c], key=_version_sort_key, reverse=True)
    flashes = sorted(
        [c for c in candidates if "flash" in c and "flash-lite" not in c],
        key=_version_sort_key,
        reverse=True,
    )
    primary = flash_lites[0] if flash_lites else FALLBACK_PRIMARY_MODEL
    secondary = flashes[0] if flashes else FALLBACK_SECONDARY_MODEL
    return primary, secondary


class GeminiAdapter(ModelAdapter):
    """Gemini multimodal adapter using the google-genai SDK."""

    def __init__(
        self,
        api_key: str,
        model_name: str,
        rpm_limit: int = DEFAULT_RPM_LIMIT,
    ) -> None:
        self.model_name = model_name
        self._client = genai.Client(api_key=api_key, http_options={"timeout": 75000})
        self._limiter = TokenBucketLimiter(rpm=rpm_limit)

    def answer(self, image_bytes: bytes | None, prompt: str) -> RawResponse:
        t0 = time.perf_counter()
        contents: list[object]
        if image_bytes is not None:
            contents = [
                types.Part.from_bytes(data=image_bytes, mime_type="image/png"),
                prompt,
            ]
        else:
            contents = [prompt]

        def _invoke() -> str:
            resp = self._client.models.generate_content(
                model=self.model_name,
                contents=contents,
                config=types.GenerateContentConfig(
                    temperature=0.0,
                    response_mime_type="application/json",
                ),
            )
            return resp.text or ""

        try:
            text = call_with_retry(_invoke, limiter=self._limiter)
            elapsed = round((time.perf_counter() - t0) * 1000.0, 2)
            return RawResponse(text=text, latency_ms=elapsed)
        except Exception as exc:
            elapsed = round((time.perf_counter() - t0) * 1000.0, 2)
            msg = str(exc)
            return RawResponse(
                text="",
                latency_ms=elapsed,
                error=msg,
                quota_exhausted=is_daily_quota_error(msg),
            )
