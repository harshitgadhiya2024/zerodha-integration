"""
MongoDB connection and utilities
"""
import logging
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.config import settings

logger = logging.getLogger(__name__)

# Global MongoDB client
_mongodb_client: Optional[AsyncIOMotorClient] = None
_mongodb_database: Optional[AsyncIOMotorDatabase] = None


async def connect_to_mongodb():
    """
    Connect to MongoDB database
    """
    global _mongodb_client, _mongodb_database
    
    try:
        logger.info(f"Connecting to MongoDB at {settings.MONGODB_URL}")
        _mongodb_client = AsyncIOMotorClient(settings.MONGODB_URL)
        _mongodb_database = _mongodb_client[settings.MONGODB_DB_NAME]
        
        # Test connection
        await _mongodb_client.admin.command('ping')
        logger.info("Successfully connected to MongoDB")
        
        # Create indexes
        await create_indexes()
        
    except Exception as e:
        logger.error(f"Failed to connect to MongoDB: {e}")
        raise


async def close_mongodb_connection():
    """
    Close MongoDB connection
    """
    global _mongodb_client
    
    if _mongodb_client:
        logger.info("Closing MongoDB connection")
        _mongodb_client.close()
        logger.info("MongoDB connection closed")


async def create_indexes():
    """
    Create database indexes for better performance
    """
    global _mongodb_database
    
    if _mongodb_database is None:
        return
    
    try:
        # Create unique index on user_id
        await _mongodb_database.users.create_index("user_id", unique=True)
        
        # Create unique index on username
        await _mongodb_database.users.create_index("username", unique=True)
        
        # Create unique index on email
        await _mongodb_database.users.create_index("email", unique=True)
        
        # Create index on created_at for sorting
        await _mongodb_database.users.create_index("created_at")
        
        logger.info("Database indexes created successfully")
        
    except Exception as e:
        logger.error(f"Failed to create indexes: {e}")


async def get_database() -> AsyncIOMotorDatabase:
    """
    Get MongoDB database instance
    
    Returns:
        MongoDB database instance
    """
    global _mongodb_database
    
    if _mongodb_database is None:
        raise RuntimeError("Database not initialized. Call connect_to_mongodb() first.")
    
    return _mongodb_database


def get_database_sync() -> AsyncIOMotorDatabase:
    """
    Get MongoDB database instance synchronously (for dependency injection)
    
    Returns:
        MongoDB database instance
    """
    global _mongodb_database
    
    if _mongodb_database is None:
        raise RuntimeError("Database not initialized. Call connect_to_mongodb() first.")
    
    return _mongodb_database

