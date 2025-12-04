"""
Cache utility functions using Redis for caching API responses and temporary data.
"""

import json
from typing import Optional, Any
from src.database import redis


async def get_cached(key: str) -> Optional[Any]:
    """
    Get a cached value from Redis.
    Automatically deserializes JSON strings.

    Args:
        key: The cache key

    Returns:
        The cached value, or None if not found or Redis is unavailable
    """
    if not redis.get_redis():
        return None

    try:
        value = await redis.redis_get(key)
        if value:
            # Try to deserialize as JSON, fallback to string
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return value
        return None
    except Exception as e:
        print(f"Error getting cache for key '{key}': {str(e)}")
        return None


async def set_cached(
    key: str, value: Any, expire_seconds: Optional[int] = 3600
) -> bool:
    """
    Cache a value in Redis.
    Automatically serializes non-string values to JSON.

    Args:
        key: The cache key
        value: The value to cache (will be JSON serialized if not a string)
        expire_seconds: Expiration time in seconds (default: 3600 = 1 hour)

    Returns:
        True if successful, False otherwise
    """
    if not redis.get_redis():
        return False

    try:
        # Serialize non-string values to JSON
        if isinstance(value, str):
            serialized_value = value
        else:
            serialized_value = json.dumps(value)

        return await redis.redis_set(key, serialized_value, expire_seconds)
    except Exception as e:
        print(f"Error setting cache for key '{key}': {str(e)}")
        return False


async def delete_cached(key: str) -> bool:
    """
    Delete a cached value from Redis.

    Args:
        key: The cache key

    Returns:
        True if successful, False otherwise
    """
    return await redis.redis_delete(key)


async def cache_key_exists(key: str) -> bool:
    """
    Check if a cache key exists in Redis.

    Args:
        key: The cache key

    Returns:
        True if key exists, False otherwise
    """
    return await redis.redis_exists(key)


# Example usage patterns


async def cache_api_response(
    endpoint: str, params: dict, response: Any, ttl: int = 3600
):
    """
    Cache an API response with a composite key based on endpoint and parameters.

    Args:
        endpoint: The API endpoint
        params: Request parameters
        response: The response to cache
        ttl: Time to live in seconds (default: 1 hour)
    """
    # Create a composite cache key
    params_str = json.dumps(params, sort_keys=True)
    cache_key = f"api:{endpoint}:{params_str}"

    await set_cached(cache_key, response, expire_seconds=ttl)


async def get_cached_api_response(endpoint: str, params: dict) -> Optional[Any]:
    """
    Get a cached API response.

    Args:
        endpoint: The API endpoint
        params: Request parameters

    Returns:
        The cached response, or None if not found
    """
    params_str = json.dumps(params, sort_keys=True)
    cache_key = f"api:{endpoint}:{params_str}"

    return await get_cached(cache_key)


async def cache_session_data(session_id: str, data: dict, ttl: int = 7200):
    """
    Cache session data in Redis.

    Args:
        session_id: The session identifier
        data: Session data to cache
        ttl: Time to live in seconds (default: 2 hours)
    """
    cache_key = f"session:{session_id}"
    await set_cached(cache_key, data, expire_seconds=ttl)


async def get_cached_session_data(session_id: str) -> Optional[dict]:
    """
    Get cached session data.

    Args:
        session_id: The session identifier

    Returns:
        The cached session data, or None if not found
    """
    cache_key = f"session:{session_id}"
    cached = await get_cached(cache_key)
    return cached


# ========== Generation Count Functions (24-hour daily limit) ==========


async def get_generation_count(ip_address: str) -> int:
    """
    Get the current generation count for an IP address.
    Returns 0 if the key doesn't exist (first generation of the day).

    Args:
        ip_address: The IP address to check

    Returns:
        The current generation count (0 if not found)
    """
    if not redis.get_redis():
        print(f"Redis not available - returning 0 for IP '{ip_address}'")
        return 0

    cache_key = f"generations:{ip_address}"
    try:
        value = await redis.redis_get(cache_key)
        if value:
            # Try to parse as integer
            try:
                count = int(value)
                print(f"Rate limit check for IP '{ip_address}': {count} generations")
                return count
            except (ValueError, TypeError):
                print(f"Invalid generation count value for IP '{ip_address}': {value}")
                return 0
        print(f"First generation for IP '{ip_address}' (no existing count)")
        return 0
    except Exception as e:
        print(f"Error getting generation count for IP '{ip_address}': {str(e)}")
        return 0


async def increment_generation_count(ip_address: str, ttl_seconds: int = 86400) -> int:
    """
    Increment the generation count for an IP address.
    Sets the count to 1 if it doesn't exist, otherwise increments by 1.
    The key will automatically expire after ttl_seconds (default: 86400 = 24 hours).

    Args:
        ip_address: The IP address
        ttl_seconds: Time to live in seconds (default: 86400 = 24 hours)

    Returns:
        The new generation count after incrementing
    """
    if not redis.get_redis():
        print(f"Redis not available - allowing generation for IP '{ip_address}'")
        return 1  # If Redis is unavailable, allow generation

    cache_key = f"generations:{ip_address}"
    try:
        # Get current count directly from Redis
        value = await redis.redis_get(cache_key)
        current_count = 0
        if value:
            try:
                current_count = int(value)
            except (ValueError, TypeError):
                print(f"Invalid count value for IP '{ip_address}': {value}")
                current_count = 0

        # Increment
        new_count = current_count + 1

        # Save with TTL (Redis will auto-expire after 24 hours, resetting to 0)
        success = await redis.redis_set(
            cache_key, str(new_count), expire_seconds=ttl_seconds
        )

        if success:
            print(
                f"✓ Incremented generation count for IP '{ip_address}': {current_count} -> {new_count} (TTL: {ttl_seconds}s)"
            )
        else:
            print(f"✗ Failed to save generation count for IP '{ip_address}'")

        return new_count
    except Exception as e:
        print(f"Error incrementing generation count for IP '{ip_address}': {str(e)}")
        return 1  # On error, allow generation


# ========== Async Job Management ==========


async def create_job(job_id: str, job_data: dict, ttl_seconds: int = 3600) -> bool:
    """
    Create a new job entry in Redis.

    Args:
        job_id: Unique job identifier
        job_data: Job data including status, progress, etc.
        ttl_seconds: Time to live in seconds (default: 1 hour)

    Returns:
        True if successful, False otherwise
    """
    cache_key = f"job:{job_id}"
    return await set_cached(cache_key, job_data, expire_seconds=ttl_seconds)


async def get_job(job_id: str) -> Optional[dict]:
    """
    Get job data from Redis.

    Args:
        job_id: Unique job identifier

    Returns:
        Job data dictionary or None if not found
    """
    cache_key = f"job:{job_id}"
    return await get_cached(cache_key)


async def update_job(job_id: str, job_data: dict, ttl_seconds: int = 3600) -> bool:
    """
    Update an existing job in Redis.

    Args:
        job_id: Unique job identifier
        job_data: Updated job data
        ttl_seconds: Time to live in seconds (default: 1 hour)

    Returns:
        True if successful, False otherwise
    """
    cache_key = f"job:{job_id}"
    return await set_cached(cache_key, job_data, expire_seconds=ttl_seconds)
