"""Async-safe rate limiter to comply with OpenStreetMap Nominatim 1 req/sec policy."""

import asyncio
import time


class AsyncRateLimiter:
    """Enforces a minimum time interval between outbound API requests."""

    def __init__(self, min_interval_sec: float = 1.1) -> None:
        self.min_interval_sec = min_interval_sec
        self._lock = asyncio.Lock()
        self._last_call_monotonic: float = 0.0

    async def acquire(self) -> None:
        async with self._lock:
            now = time.monotonic()
            elapsed = now - self._last_call_monotonic
            wait_for = self.min_interval_sec - elapsed
            if wait_for > 0:
                await asyncio.sleep(wait_for)
            self._last_call_monotonic = time.monotonic()
