import time
from collections import defaultdict, deque

from backend.utils.response import AppError


class RateLimiter:
    def __init__(self, limit_per_minute: int):
        self.limit_per_minute = limit_per_minute
        self.buckets = defaultdict(deque)

    def check(self, identifier: str, limit: int | None = None) -> None:
        now = time.monotonic()
        window = 60.0
        max_requests = limit or self.limit_per_minute
        bucket = self.buckets[identifier]
        while bucket and now - bucket[0] > window:
            bucket.popleft()
        if len(bucket) >= max_requests:
            raise AppError("Rate limit exceeded", code=429, error_type="RATE_LIMIT_EXCEEDED")
        bucket.append(now)


def client_identifier(request) -> str:
    forwarded = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
    if forwarded:
        return forwarded
    if request.client and request.client.host:
        return request.client.host
    return "unknown"
