"""Login rate limiting with Redis backend when available and in-memory fallback."""
from collections import defaultdict, deque
import threading
import time
from typing import Deque, Dict

from app.core.config import get_settings


class LoginRateLimiter:
    """Simple sliding-window rate limiter keyed by client IP + email hash."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)
        self._redis_client = None
        settings = get_settings()
        if settings.USE_CELERY and settings.REDIS_URL:
            try:
                import redis

                client = redis.from_url(settings.REDIS_URL, socket_connect_timeout=1)
                client.ping()
                self._redis_client = client
            except Exception:
                self._redis_client = None

    def check_and_record(self, key: str) -> bool:
        """Return True if request is allowed, False if rate limited."""
        settings = get_settings()
        window = settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS
        limit = settings.LOGIN_RATE_LIMIT_MAX_REQUESTS
        now = time.time()

        if self._redis_client is not None:
            try:
                redis_key = f"lablytics:rl:login:{key}"
                pipe = self._redis_client.pipeline()
                pipe.zremrangebyscore(redis_key, 0, now - window)
                pipe.zcard(redis_key)
                pipe.zadd(redis_key, {str(now): now})
                pipe.expire(redis_key, window + 5)
                results = pipe.execute()
                return int(results[1]) < limit
            except Exception:
                # Fall back to local limiter if Redis becomes unreachable
                pass

        with self._lock:
            bucket = self._hits[key]
            cutoff = now - window
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                return False
            bucket.append(now)
            return True

    def reset(self) -> None:
        """Reset in-memory state (used by unit tests)."""
        with self._lock:
            self._hits.clear()


rate_limiter = LoginRateLimiter()
