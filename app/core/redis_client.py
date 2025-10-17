"""Redis client configuration."""

import redis
from app.core.config import settings

# Create Redis client
redis_client = redis.from_url(settings.redis_url, decode_responses=True)


def get_redis():
    """Get Redis client instance."""
    return redis_client
