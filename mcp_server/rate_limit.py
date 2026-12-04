from __future__ import annotations

import threading
import time
from collections import deque

from mcp_server.errors import RateLimitExceeded


class RateLimiter:
    """Sliding-window per-key rate limiter (thread-safe)."""

    def __init__(self, max_calls: int = 60, window_seconds: float = 60.0) -> None:
        if max_calls <= 0 or window_seconds <= 0:
            raise ValueError("max_calls and window_seconds must be positive")
        self.max_calls = max_calls
        self.window = window_seconds
        self._calls: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        now = time.monotonic()
        cutoff = now - self.window
        with self._lock:
            bucket = self._calls.setdefault(key, deque())
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_calls:
                retry_in = self.window - (now - bucket[0])
                raise RateLimitExceeded(
                    f"rate limit exceeded for {key!r}",
                    data={"retry_in_seconds": round(retry_in, 2)},
                )
            bucket.append(now)

    def reset(self, key: str | None = None) -> None:
        with self._lock:
            if key is None:
                self._calls.clear()
            else:
                self._calls.pop(key, None)
