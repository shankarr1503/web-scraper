"""Cache storage for scraped data using Redis."""

from typing import Any, Optional, Union
import json
import pickle
from datetime import datetime, timedelta


class CacheStorage:
    """Redis-based cache storage for scraped content."""

    def __init__(self, connection_string: str = "redis://localhost:6379/0"):
        """
        Initialize cache storage.

        Args:
            connection_string: Redis connection string
        """
        self.connection_string = connection_string
        self.client = None

    def connect(self):
        """Connect to Redis."""
        import redis
        self.client = redis.from_url(self.connection_string)

    def disconnect(self):
        """Close connection."""
        if self.client:
            self.client.close()

    def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
        serialize: bool = True
    ) -> bool:
        """
        Set a cache value.

        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds
            serialize: Whether to serialize to JSON

        Returns:
            True if successful
        """
        if not self.client:
            self.connect()

        if serialize:
            value = json.dumps(value, default=str)

        if ttl:
            return self.client.setex(key, ttl, value)
        return self.client.set(key, value)

    def get(self, key: str, deserialize: bool = True) -> Optional[Any]:
        """
        Get a cache value.

        Args:
            key: Cache key
            deserialize: Whether to deserialize from JSON

        Returns:
            Cached value or None
        """
        if not self.client:
            self.connect()

        value = self.client.get(key)
        if value is None:
            return None

        if deserialize:
            return json.loads(value)
        return value

    def delete(self, key: str) -> bool:
        """Delete a cache key."""
        if not self.client:
            self.connect()
        return bool(self.client.delete(key))

    def exists(self, key: str) -> bool:
        """Check if key exists."""
        if not self.client:
            self.connect()
        return bool(self.client.exists(key))

    def set_page_cache(self, url: str, content: str, ttl: int = 3600):
        """
        Cache a scraped page.

        Args:
            url: Page URL (used as key)
            content: Page HTML content
            ttl: Time to live in seconds (default: 1 hour)
        """
        cache_key = f"page:{url}"
        self.set(cache_key, {"url": url, "content": content, "cached_at": datetime.now().isoformat()}, ttl)

    def get_page_cache(self, url: str) -> Optional[str]:
        """
        Get cached page content.

        Args:
            url: Page URL

        Returns:
            Cached content or None
        """
        cache_key = f"page:{url}"
        data = self.get(cache_key, deserialize=True)
        return data["content"] if data else None

    def increment_rate_limit(self, identifier: str) -> int:
        """
        Increment rate limit counter.

        Args:
            identifier: Identifier (IP, user, etc.)

        Returns:
            Current count
        """
        if not self.client:
            self.connect()

        key = f"ratelimit:{identifier}"
        count = self.client.incr(key)
        if count == 1:
            self.client.expire(key, 60)  # 1 minute window
        return count

    def get_rate_limit(self, identifier: str) -> int:
        """Get current rate limit count."""
        if not self.client:
            self.connect()

        key = f"ratelimit:{identifier}"
        return int(self.client.get(key) or 0)


class MemoryCache:
    """In-memory cache for testing or simple use cases."""

    def __init__(self):
        self._cache = {}
        self._expiry = {}

    def set(self, key: str, value: Any, ttl: Optional[int] = None):
        """Set cache value."""
        self._cache[key] = value
        if ttl:
            self._expiry[key] = datetime.now() + timedelta(seconds=ttl)

    def get(self, key: str) -> Optional[Any]:
        """Get cache value."""
        if key in self._expiry:
            if datetime.now() > self._expiry[key]:
                del self._cache[key]
                del self._expiry[key]
                return None
        return self._cache.get(key)

    def delete(self, key: str):
        """Delete cache key."""
        self._cache.pop(key, None)
        self._expiry.pop(key, None)

    def clear(self):
        """Clear all cache."""
        self._cache.clear()
        self._expiry.clear()