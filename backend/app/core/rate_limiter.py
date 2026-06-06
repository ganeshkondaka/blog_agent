# =============================================================================
# core/rate_limiter.py
#
# PURPOSE:
#   Protect the POST /agent/run endpoint from being called too rapidly.
#   Each call triggers multiple OpenAI API requests + 2 platform API calls,
#   so unguarded bursts would exhaust quotas and inflate costs.
#
# ALGORITHM — Sliding-window counter per client IP:
#   - Keep a list of call timestamps per key (usually the client IP).
#   - On each request, evict timestamps older than `period` seconds.
#   - If the remaining count < max_calls → allow and record the timestamp.
#   - Otherwise → reject with HTTP 429.
#
# WHERE IT IS CALLED:
#   api/routes/agent.py → run_agent() → first thing before any DB work.
#
# SCALING NOTE:
#   State lives in process memory only. For multi-worker / load-balanced
#   deployments, replace with a Redis INCR+EXPIRE implementation or
#   integrate a library like `slowapi` which uses Redis under the hood.
# =============================================================================

from collections import defaultdict
from time import time


class APIRateLimiter:
    """
    Token-bucket rate limiter for API endpoints.
    Default: max 10 calls per 60-second window per key (e.g. client IP).
    For multi-process deployments, replace with a Redis-backed implementation.
    """

    def __init__(self, max_calls: int = 10, period: int = 60) -> None:
        self.max_calls = max_calls
        self.period = period
        self._calls: dict[str, list[float]] = defaultdict(list)

    def is_allowed(self, key: str) -> bool:
        now = time()
        # Remove timestamps outside the rolling window
        self._calls[key] = [t for t in self._calls[key] if now - t < self.period]
        if len(self._calls[key]) < self.max_calls:
            self._calls[key].append(now)
            return True
        return False


# Singleton used by the /run endpoint
api_rate_limiter = APIRateLimiter(max_calls=10, period=60)
