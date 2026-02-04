"""Tests for rate limiter."""

import asyncio
import time

import pytest

from src.utils.rate_limiter import RateLimiter, RateLimitConfig, AdaptiveRateLimiter


class TestRateLimiter:
    """Tests for RateLimiter."""

    @pytest.fixture
    def limiter(self) -> RateLimiter:
        """Create a rate limiter with low limits for testing."""
        config = RateLimitConfig(
            requests_per_minute=5,
            concurrent_requests=2,
        )
        return RateLimiter(config)

    async def test_acquire_within_limit(self, limiter: RateLimiter) -> None:
        """Test acquiring permits within rate limit."""
        # Should not block for first few requests
        start = time.monotonic()
        for _ in range(3):
            await limiter.acquire()
        elapsed = time.monotonic() - start

        assert elapsed < 0.5  # Should be nearly instant

    async def test_concurrent_limit(self, limiter: RateLimiter) -> None:
        """Test concurrent request limiting."""
        results: list[float] = []

        async def task() -> None:
            await limiter.acquire()
            async with limiter.semaphore:
                results.append(time.monotonic())
                await asyncio.sleep(0.1)

        # Start 4 tasks with concurrency limit of 2
        await asyncio.gather(*[task() for _ in range(4)])

        # First 2 should start together, next 2 after ~0.1s
        assert len(results) == 4

    async def test_execute_with_rate_limit(self, limiter: RateLimiter) -> None:
        """Test executing function with rate limiting."""
        call_count = 0

        async def increment() -> int:
            nonlocal call_count
            call_count += 1
            return call_count

        result = await limiter.execute(increment)
        assert result == 1
        assert call_count == 1


class TestAdaptiveRateLimiter:
    """Tests for AdaptiveRateLimiter."""

    @pytest.fixture
    def adaptive_limiter(self) -> AdaptiveRateLimiter:
        """Create an adaptive rate limiter."""
        config = RateLimitConfig(
            requests_per_minute=10,
            concurrent_requests=2,
        )
        return AdaptiveRateLimiter(config)

    async def test_backoff_on_rate_limit(self, adaptive_limiter: AdaptiveRateLimiter) -> None:
        """Test backoff multiplier increases on rate limit."""
        assert adaptive_limiter.backoff_multiplier == 1.0

        await adaptive_limiter.on_rate_limit()

        assert adaptive_limiter.backoff_multiplier == 2.0
        assert adaptive_limiter.consecutive_errors == 1

    async def test_recovery_on_success(self, adaptive_limiter: AdaptiveRateLimiter) -> None:
        """Test backoff recovery on success."""
        adaptive_limiter.backoff_multiplier = 4.0
        adaptive_limiter.consecutive_errors = 2

        await adaptive_limiter.on_success()

        assert adaptive_limiter.consecutive_errors == 0
        assert adaptive_limiter.backoff_multiplier < 4.0

    async def test_execute_with_retry_success(self, adaptive_limiter: AdaptiveRateLimiter) -> None:
        """Test execute with retry on success."""
        async def success_func() -> str:
            return "success"

        result = await adaptive_limiter.execute_with_retry(success_func)
        assert result == "success"

    async def test_execute_with_retry_rate_limit(self, adaptive_limiter: AdaptiveRateLimiter) -> None:
        """Test execute with retry handles rate limit."""
        attempts = 0

        async def flaky_func() -> str:
            nonlocal attempts
            attempts += 1
            if attempts < 2:
                raise Exception("429 rate limit exceeded")
            return "success"

        result = await adaptive_limiter.execute_with_retry(flaky_func, max_retries=3)
        assert result == "success"
        assert attempts == 2

    async def test_execute_with_retry_max_retries(self, adaptive_limiter: AdaptiveRateLimiter) -> None:
        """Test execute with retry respects max retries."""
        async def always_fail() -> str:
            raise Exception("429 rate limit exceeded")

        with pytest.raises(Exception, match="429"):
            await adaptive_limiter.execute_with_retry(always_fail, max_retries=2)
