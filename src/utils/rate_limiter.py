"""Rate limiting utility for respectful web scraping."""

import time
import threading
from collections import deque
from typing import Optional


class RateLimiter:
    """Token bucket rate limiter for API/scraping requests."""

    def __init__(self, requests_per_minute: int = 30, burst_size: Optional[int] = None):
        """
        Initialize rate limiter.

        Args:
            requests_per_minute: Maximum requests allowed per minute
            burst_size: Maximum burst size (defaults to requests_per_minute)
        """
        self.requests_per_minute = requests_per_minute
        self.burst_size = burst_size or requests_per_minute
        self.tokens = self.burst_size
        self.last_update = time.time()
        self.lock = threading.Lock()
        self.request_times = deque(maxlen=self.burst_size)

    def _refill_tokens(self):
        """Refill tokens based on elapsed time."""
        now = time.time()
        elapsed = now - self.last_update
        tokens_to_add = elapsed * (self.requests_per_minute / 60.0)
        self.tokens = min(self.burst_size, self.tokens + tokens_to_add)
        self.last_update = now

    def acquire(self, tokens: int = 1) -> float:
        """
        Acquire tokens, waiting if necessary.

        Args:
            tokens: Number of tokens to acquire

        Returns:
            Time waited in seconds
        """
        with self.lock:
            self._refill_tokens()

            wait_time = 0.0
            if self.tokens < tokens:
                # Calculate wait time
                tokens_needed = tokens - self.tokens
                wait_time = tokens_needed / (self.requests_per_minute / 60.0)
                time.sleep(wait_time)
                self._refill_tokens()

            self.tokens -= tokens
            self.request_times.append(time.time())
            return wait_time

    def wait(self):
        """Wait for the next available request slot."""
        self.acquire(1)

    @property
    def available_tokens(self) -> float:
        """Get current available tokens."""
        with self.lock:
            self._refill_tokens()
            return self.tokens


class AdaptiveRateLimiter(RateLimiter):
    """Rate limiter that adapts based on server responses."""

    def __init__(self, initial_rate: int = 30):
        super().__init__(requests_per_minute=initial_rate)
        self.base_rate = initial_rate
        self.error_count = 0
        self.success_count = 0

    def report_success(self):
        """Report a successful request."""
        with self.lock:
            self.success_count += 1
            if self.success_count >= 10 and self.error_count == 0:
                # Increase rate gradually
                new_rate = min(self.base_rate * 2, self.requests_per_minute + 5)
                self.requests_per_minute = int(new_rate)
                self.burst_size = int(new_rate)
                self.success_count = 0

    def report_error(self, is_rate_limit: bool = False):
        """Report a failed request."""
        with self.lock:
            self.error_count += 1
            if is_rate_limit or self.error_count >= 3:
                # Decrease rate
                new_rate = max(5, self.requests_per_minute - 10)
                self.requests_per_minute = int(new_rate)
                self.burst_size = int(new_rate)
                self.error_count = 0