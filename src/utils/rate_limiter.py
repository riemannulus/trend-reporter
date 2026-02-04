"""Rate limiter for API calls."""

import asyncio
import time
from collections import deque
from dataclasses import dataclass
from typing import TypeVar, Callable, Awaitable

T = TypeVar("T")


@dataclass
class RateLimitConfig:
    """Rate limit configuration."""
    requests_per_minute: int
    tokens_per_minute: int = 250000
    concurrent_requests: int = 5


class RateLimiter:
    """Token bucket rate limiter for API calls."""

    def __init__(self, config: RateLimitConfig) -> None:
        self.config = config
        self.semaphore = asyncio.Semaphore(config.concurrent_requests)
        self.request_times: deque[float] = deque()
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        """Acquire permission to make a request."""
        async with self._lock:
            now = time.monotonic()

            # Remove old timestamps (older than 1 minute)
            while self.request_times and self.request_times[0] < now - 60:
                self.request_times.popleft()

            # Wait if at rate limit
            if len(self.request_times) >= self.config.requests_per_minute:
                wait_time = 60 - (now - self.request_times[0])
                if wait_time > 0:
                    await asyncio.sleep(wait_time)
                    # Retry after waiting
                    return await self.acquire()

            # Record this request
            self.request_times.append(now)

    async def execute(
        self,
        func: Callable[..., Awaitable[T]],
        *args,
        **kwargs,
    ) -> T:
        """Execute a function with rate limiting."""
        await self.acquire()
        async with self.semaphore:
            return await func(*args, **kwargs)


class AdaptiveRateLimiter(RateLimiter):
    """Rate limiter that adapts to 429 errors."""

    def __init__(self, config: RateLimitConfig) -> None:
        super().__init__(config)
        self.backoff_multiplier = 1.0
        self.consecutive_errors = 0

    async def on_success(self) -> None:
        """Called on successful request."""
        self.consecutive_errors = 0
        self.backoff_multiplier = max(1.0, self.backoff_multiplier * 0.9)

    async def on_rate_limit(self) -> None:
        """Called when rate limit hit (429 error)."""
        self.consecutive_errors += 1
        self.backoff_multiplier = min(10.0, self.backoff_multiplier * 2)

        # Exponential backoff
        wait_time = 2 ** self.consecutive_errors
        await asyncio.sleep(wait_time)

    async def execute_with_retry(
        self,
        func: Callable[..., Awaitable[T]],
        *args,
        max_retries: int = 3,
        **kwargs,
    ) -> T:
        """Execute with automatic retry on rate limit."""
        last_error: Exception | None = None

        for attempt in range(max_retries):
            try:
                result = await self.execute(func, *args, **kwargs)
                await self.on_success()
                return result
            except Exception as e:
                last_error = e
                error_str = str(e).lower()

                if "429" in error_str or "rate" in error_str:
                    await self.on_rate_limit()
                else:
                    raise

        if last_error:
            raise last_error
        raise RuntimeError("Max retries exceeded")
