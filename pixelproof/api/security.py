"""Security middleware, headers, request size guards, and rate/quota limiters."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from datetime import UTC, datetime

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from pixelproof.constants import LIVE_EVAL_PER_IP_RPM, MAX_REQUEST_BODY_BYTES


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach hardened security headers and enforce request body size limits."""

    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                if int(content_length) > MAX_REQUEST_BODY_BYTES:
                    return JSONResponse(
                        status_code=413,
                        content={"detail": "Request payload exceeds maximum allowed size."},
                    )
            except ValueError:
                return JSONResponse(status_code=400, content={"detail": "Invalid Content-Length header."})

        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; "
            "img-src 'self' data: blob:; "
            "style-src 'self' 'unsafe-inline'; "
            "script-src 'self'; "
            "font-src 'self' data:; "
            "connect-src 'self'; "
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            "form-action 'self'",
        )
        return response


class LiveEvalQuotaTracker:
    """Enforce daily global cap and per-IP sliding-window rate limits for /api/evaluate-one."""

    def __init__(self, daily_cap: int, per_ip_rpm: int = LIVE_EVAL_PER_IP_RPM) -> None:
        self.daily_cap = max(1, daily_cap)
        self.per_ip_rpm = max(1, per_ip_rpm)
        self._lock = threading.Lock()
        self._day_key = datetime.now(UTC).strftime("%Y-%m-%d")
        self._daily_used = 0
        self._ip_hits: dict[str, deque[float]] = defaultdict(deque)

    def _roll_day_if_needed(self) -> None:
        today = datetime.now(UTC).strftime("%Y-%m-%d")
        if today != self._day_key:
            self._day_key = today
            self._daily_used = 0

    def remaining_daily(self) -> int:
        with self._lock:
            self._roll_day_if_needed()
            return max(0, self.daily_cap - self._daily_used)

    def check_and_consume(self, client_ip: str) -> tuple[bool, str | None, int]:
        """Check per-IP and daily limits; consume 1 daily slot if allowed."""
        now = time.monotonic()
        with self._lock:
            self._roll_day_if_needed()
            hits = self._ip_hits[client_ip]
            while hits and (now - hits[0]) > 60.0:
                hits.popleft()
            if len(hits) >= self.per_ip_rpm:
                rem = max(0, self.daily_cap - self._daily_used)
                return False, f"Rate limit exceeded: max {self.per_ip_rpm} live evaluations per minute per IP.", rem
            if self._daily_used >= self.daily_cap:
                return False, f"Global daily live-evaluation quota ({self.daily_cap}) reached for today.", 0
            hits.append(now)
            self._daily_used += 1
            return True, None, max(0, self.daily_cap - self._daily_used)
