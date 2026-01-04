"""
Cache Service using Redis

Provides caching functionality for API responses and embeddings.
"""

import json
import hashlib
from typing import Any, Optional

from app.config import get_settings


class CacheService:
    """
    Redis-based caching service.

    Features:
    - Key generation from function arguments
    - TTL-based expiration
    - JSON serialization
    """

    def __init__(self):
        self.settings = get_settings()
        self._client = None

    @property
    def client(self):
        """Lazy initialize Redis client"""
        if self._client is None:
            try:
                import redis
                self._client = redis.from_url(
                    self.settings.redis_url,
                    decode_responses=True
                )
            except Exception as e:
                print(f"Redis connection failed: {e}")
                self._client = None
        return self._client

    def _generate_key(self, prefix: str, *args, **kwargs) -> str:
        """Generate a cache key from arguments"""
        key_data = json.dumps({"args": args, "kwargs": kwargs}, sort_keys=True)
        key_hash = hashlib.md5(key_data.encode()).hexdigest()
        return f"{prefix}:{key_hash}"

    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache.

        Args:
            key: Cache key

        Returns:
            Cached value or None
        """
        if self.client is None:
            return None

        try:
            value = self.client.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception:
            return None

    def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None
    ) -> bool:
        """
        Set value in cache.

        Args:
            key: Cache key
            value: Value to cache
            ttl: Time-to-live in seconds (defaults to config)

        Returns:
            Success status
        """
        if self.client is None:
            return False

        try:
            ttl = ttl or self.settings.cache_ttl
            serialized = json.dumps(value)
            self.client.setex(key, ttl, serialized)
            return True
        except Exception:
            return False

    def delete(self, key: str) -> bool:
        """
        Delete key from cache.

        Args:
            key: Cache key

        Returns:
            Success status
        """
        if self.client is None:
            return False

        try:
            self.client.delete(key)
            return True
        except Exception:
            return False

    def get_or_set(
        self,
        key: str,
        factory: callable,
        ttl: Optional[int] = None
    ) -> Any:
        """
        Get value from cache or compute and cache it.

        Args:
            key: Cache key
            factory: Function to compute value if not cached
            ttl: Time-to-live in seconds

        Returns:
            Cached or computed value
        """
        cached = self.get(key)
        if cached is not None:
            return cached

        value = factory()
        self.set(key, value, ttl)
        return value

    def clear_prefix(self, prefix: str) -> int:
        """
        Clear all keys with a given prefix.

        Args:
            prefix: Key prefix to clear

        Returns:
            Number of keys deleted
        """
        if self.client is None:
            return 0

        try:
            pattern = f"{prefix}:*"
            keys = self.client.keys(pattern)
            if keys:
                return self.client.delete(*keys)
            return 0
        except Exception:
            return 0


# Singleton instance
_cache_service: Optional[CacheService] = None


def get_cache_service() -> CacheService:
    """Get singleton instance of CacheService"""
    global _cache_service
    if _cache_service is None:
        _cache_service = CacheService()
    return _cache_service


def cache_response(prefix: str, ttl: Optional[int] = None):
    """
    Decorator to cache function responses.

    Args:
        prefix: Cache key prefix
        ttl: Time-to-live in seconds
    """
    def decorator(func):
        async def async_wrapper(*args, **kwargs):
            cache = get_cache_service()
            key = cache._generate_key(prefix, *args, **kwargs)

            cached = cache.get(key)
            if cached is not None:
                return cached

            result = await func(*args, **kwargs)
            cache.set(key, result, ttl)
            return result

        def sync_wrapper(*args, **kwargs):
            cache = get_cache_service()
            key = cache._generate_key(prefix, *args, **kwargs)

            cached = cache.get(key)
            if cached is not None:
                return cached

            result = func(*args, **kwargs)
            cache.set(key, result, ttl)
            return result

        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator
