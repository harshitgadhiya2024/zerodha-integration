"""
Database connections
"""
from app.database.mongodb import (
    connect_to_mongodb,
    close_mongodb_connection,
    get_database,
    create_indexes
)
from app.database.redis_client import (
    connect_to_redis,
    close_redis_connection,
    get_redis,
    cache_set,
    cache_get,
    cache_delete,
    cache_clear_user
)

__all__ = [
    "connect_to_mongodb",
    "close_mongodb_connection",
    "get_database",
    "create_indexes",
    "connect_to_redis",
    "close_redis_connection",
    "get_redis",
    "cache_set",
    "cache_get",
    "cache_delete",
    "cache_clear_user"
]

