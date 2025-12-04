"""
Redis client module for Upstash Redis integration
"""

import asyncio
import logging
from typing import Optional, Any
from upstash_redis import Redis
from src.config import settings

logger = logging.getLogger(__name__)

# Global Redis client instance
redis_client: Optional[Redis] = None


def get_redis() -> Optional[Redis]:
    """
    Get the Redis client instance.
    Returns None if Redis is not configured.
    """
    return redis_client


async def init_redis() -> bool:
    """
    Initialize Redis connection using Upstash REST API credentials.
    Returns True if initialization successful, False otherwise.
    """
    global redis_client

    # Check if Redis credentials are provided
    url = (
        settings.UPSTASH_REDIS_REST_URL.strip()
        if settings.UPSTASH_REDIS_REST_URL
        else ""
    )
    token = (
        settings.UPSTASH_REDIS_REST_TOKEN.strip()
        if settings.UPSTASH_REDIS_REST_TOKEN
        else ""
    )

    if not url or not token:
        logger.warning(
            "Upstash Redis credentials not provided. Redis functionality will be disabled."
        )
        return False

    try:
        redis_client = Redis(
            url=url,
            token=token,
        )

        # Test connection with a ping (run in thread pool to avoid blocking)
        result = await asyncio.to_thread(redis_client.ping)
        if result:
            logger.info("Successfully connected to Upstash Redis")
            return True
        else:
            logger.error("Failed to connect to Upstash Redis: ping failed")
            redis_client = None
            return False

    except Exception as e:
        error_msg = str(e)
        logger.error(f"Failed to initialize Redis connection: {error_msg}")

        # Provide more specific error messages
        if "WRONGPASS" in error_msg or "unauthorized" in error_msg.lower():
            logger.error(
                "Authentication failed. Please check:\n"
                "1. UPSTASH_REDIS_REST_TOKEN is correct\n"
                "2. Token matches the database URL\n"
                "3. Token hasn't expired or been revoked\n"
                "4. No extra spaces or newlines in the token"
            )

        redis_client = None
        return False


async def close_redis():
    """
    Close Redis connection if it exists.
    Note: Upstash REST API doesn't require explicit connection closing,
    but we'll reset the client for cleanup.
    """
    global redis_client
    if redis_client:
        logger.info("Closing Redis connection")
        redis_client = None


async def check_redis_health() -> bool:
    """
    Check if Redis connection is healthy.
    Returns True if Redis is connected and responsive, False otherwise.
    """
    if not redis_client:
        return False

    try:
        result = await asyncio.to_thread(redis_client.ping)
        return result is True
    except Exception as e:
        logger.error(f"Redis health check failed: {str(e)}")
        return False


# ========== Helper functions for common Redis operations ==========
async def redis_get(key: str) -> Optional[str]:
    """
    Get a value from Redis by key.
    Returns the value as string, or None if key doesn't exist or Redis is not available.
    """
    if not redis_client:
        return None

    try:
        result = await asyncio.to_thread(redis_client.get, key)
        return result if result else None
    except Exception as e:
        logger.error(f"Redis GET error for key '{key}': {str(e)}")
        return None


async def redis_set(key: str, value: str, expire_seconds: Optional[int] = None) -> bool:
    """
    Set a value in Redis.
    If expire_seconds is provided, the key will expire after that many seconds.
    Returns True if successful, False otherwise.
    """
    if not redis_client:
        return False

    try:
        if expire_seconds:
            await asyncio.to_thread(redis_client.setex, key, expire_seconds, value)
        else:
            await asyncio.to_thread(redis_client.set, key, value)
        return True
    except Exception as e:
        logger.error(f"Redis SET error for key '{key}': {str(e)}")
        return False


async def redis_delete(key: str) -> bool:
    """
    Delete a key from Redis.
    Returns True if successful, False otherwise.
    """
    if not redis_client:
        return False

    try:
        await asyncio.to_thread(redis_client.delete, key)
        return True
    except Exception as e:
        logger.error(f"Redis DELETE error for key '{key}': {str(e)}")
        return False


async def redis_exists(key: str) -> bool:
    """
    Check if a key exists in Redis.
    Returns True if key exists, False otherwise.
    """
    if not redis_client:
        return False

    try:
        result = await asyncio.to_thread(redis_client.exists, key)
        return result > 0
    except Exception as e:
        logger.error(f"Redis EXISTS error for key '{key}': {str(e)}")
        return False


async def redis_set_hash(key: str, mapping: dict[str, Any]) -> bool:
    """
    Set a hash in Redis.
    Returns True if successful, False otherwise.
    """
    if not redis_client:
        return False

    try:
        await asyncio.to_thread(redis_client.hset, key, mapping)
        return True
    except Exception as e:
        logger.error(f"Redis HSET error for key '{key}': {str(e)}")
        return False


async def redis_get_hash(key: str) -> Optional[dict[str, str]]:
    """
    Get a hash from Redis by key.
    Returns the hash as a dictionary, or None if key doesn't exist or Redis is not available.
    """
    if not redis_client:
        return None

    try:
        result = await asyncio.to_thread(redis_client.hgetall, key)
        return result if result else None
    except Exception as e:
        logger.error(f"Redis HGETALL error for key '{key}': {str(e)}")
        return None
