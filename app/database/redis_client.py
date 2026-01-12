"""
Redis connection and caching utilities
"""
import json
import logging
from typing import Optional, Any
import redis.asyncio as redis
from app.config import settings

logger = logging.getLogger(__name__)

# Global Redis client
_redis_client: Optional[redis.Redis] = None


async def connect_to_redis():
    """
    Connect to Redis server
    """
    global _redis_client
    
    try:
        logger.info(f"Connecting to Redis at {settings.REDIS_HOST}:{settings.REDIS_PORT}")
        
        _redis_client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            password=settings.REDIS_PASSWORD,
            decode_responses=True,
            encoding="utf-8"
        )
        
        # Test connection
        await _redis_client.ping()
        logger.info("Successfully connected to Redis")
        
    except Exception as e:
        logger.error(f"Failed to connect to Redis: {e}")
        raise


async def close_redis_connection():
    """
    Close Redis connection
    """
    global _redis_client
    
    if _redis_client:
        logger.info("Closing Redis connection")
        await _redis_client.close()
        logger.info("Redis connection closed")


async def get_redis() -> redis.Redis:
    """
    Get Redis client instance
    
    Returns:
        Redis client instance
    """
    global _redis_client
    
    if _redis_client is None:
        raise RuntimeError("Redis not initialized. Call connect_to_redis() first.")
    
    return _redis_client


async def cache_set(key: str, value: Any, expire: Optional[int] = None) -> bool:
    """
    Set a value in Redis cache
    
    Args:
        key: Cache key
        value: Value to cache (will be JSON serialized)
        expire: Expiration time in seconds (default from settings)
        
    Returns:
        True if successful, False otherwise
    """
    try:
        redis_client = await get_redis()
        
        # Serialize value to JSON
        serialized_value = json.dumps(value)
        
        # Set expiration time
        ex = expire if expire is not None else settings.REDIS_CACHE_EXPIRE
        
        await redis_client.set(key, serialized_value, ex=ex)
        return True
        
    except Exception as e:
        logger.error(f"Failed to set cache for key {key}: {e}")
        return False


async def cache_get(key: str) -> Optional[Any]:
    """
    Get a value from Redis cache
    
    Args:
        key: Cache key
        
    Returns:
        Cached value or None if not found
    """
    try:
        redis_client = await get_redis()
        value = await redis_client.get(key)
        
        if value is None:
            return None
        
        # Deserialize JSON value
        return json.loads(value)
        
    except Exception as e:
        logger.error(f"Failed to get cache for key {key}: {e}")
        return None


async def cache_delete(key: str) -> bool:
    """
    Delete a value from Redis cache
    
    Args:
        key: Cache key
        
    Returns:
        True if successful, False otherwise
    """
    try:
        redis_client = await get_redis()
        await redis_client.delete(key)
        return True
        
    except Exception as e:
        logger.error(f"Failed to delete cache for key {key}: {e}")
        return False


async def cache_clear_user(user_id: str) -> bool:
    """
    Clear all cache entries for a specific user
    
    Args:
        user_id: User ID
        
    Returns:
        True if successful, False otherwise
    """
    try:
        redis_client = await get_redis()
        
        # Find all keys for this user
        pattern = f"user:{user_id}:*"
        keys = []
        async for key in redis_client.scan_iter(match=pattern):
            keys.append(key)
        
        # Delete all keys
        if keys:
            await redis_client.delete(*keys)
        
        logger.info(f"Cleared {len(keys)} cache entries for user {user_id}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to clear cache for user {user_id}: {e}")
        return False

