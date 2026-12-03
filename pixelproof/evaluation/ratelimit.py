"""Token-bucket rate limiter and exponential backoff helper for free-tier API quotas."""

from __future__ import annotations

import random
import threading
import time
from collections.abc import Callable
from typing import TypeVar

from pixelproof.constants import DEFAULT_RPM_LIMIT

T = TypeVar("T")


class TokenBucketLimiter:
    """Thread-safe token-bucket rate limiter enforcing max requests per minute."""

    def __init__(self, rpm: int = DEFAULT_RPM_LIMIT) -> None:
        self.rpm = max(1, rpm)
        self.interval = 60.0 / float(self.rpm)
        self._lock = threading.Lock()
        self._next_allowed = 0.0

    def acquire(self, sleep_fn: Callable[[float], None] = time.sleep) -> float:
        """Wait until a request slot is available and return seconds waited."""
        with self._lock:
            now = time.monotonic()
            wait_sec = max(0.0, self._next_allowed - now)
            self._next_allowed = max(now, self._next_allowed) + self.interval
        if wait_sec > 0:
            sleep_fn(wait_sec)
        return wait_sec


def is_daily_quota_error(err_msg: str) -> bool:
    """Detect daily / per-day quota exhaustion vs transient per-minute throttling."""
    low = err_msg.lower()
    return any(
        token in low
        for token in (
            "perday",
            "per_day",
            "daily",
            "requestsperday",
            "rpd",
            "exhausted",
            "free_tier_requests",
        )
    ) and ("perminute" not in low and "rpm" not in low)


def parse_retry_after_seconds(err_msg: str) -> float | None:
    """Extract Retry-After or 'Please retry in Xs' seconds from error text if present."""
    import re

    m = re.search(r"retry\s*(?:in|after)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*s?", err_msg, re.IGNORECASE)
    if m:
        return min(90.0, max(1.0, float(m.group(1))))
    return None


def call_with_retry(
    fn: Callable[[], T],
    limiter: TokenBucketLimiter,
    max_retries: int = 4,
    base_delay: float = 4.0,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> T:
    """Execute fn under rate limiting with exponential backoff + jitter on 429/503."""
    last_exc: Exception | None = None
    for attempt in range(max_retries + 1):
        limiter.acquire(sleep_fn=sleep_fn)
        try:
            return fn()
        except Exception as exc:
            last_exc = exc
            msg = str(exc)
            is_transient = any(code in msg for code in ("429", "503", "RESOURCE_EXHAUSTED", "UNAVAILABLE", "rate"))
            if not is_transient or attempt >= max_retries:
                raise
            if is_daily_quota_error(msg):
                raise
            retry_after = parse_retry_after_seconds(msg)
            jitter = random.uniform(0.3, 1.5)
            delay = retry_after if retry_after is not None else min(65.0, base_delay * (2**attempt) + jitter)
            sleep_fn(delay)
    assert last_exc is not None
    raise last_exc
