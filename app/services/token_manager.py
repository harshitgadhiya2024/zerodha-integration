"""
Background token management service
"""
import asyncio
import logging
from datetime import datetime
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.user import UserInDB
from app.services.zerodha_auth_automation import ZerodhaAuthAutomation
from app.database.redis_client import cache_delete

logger = logging.getLogger(__name__)


class TokenManager:
    """Manages Zerodha token generation and validation"""
    
    @staticmethod
    async def generate_token_background(user: UserInDB, db: AsyncIOMotorDatabase):
        """
        Generate Zerodha access token in background
        
        Args:
            user: User object with Zerodha credentials
            db: Database connection
        """
        try:
            logger.info(f"Starting background token generation for user {user.user_id}")
            
            # Create automation instance
            auth_automation = ZerodhaAuthAutomation(
                user_id=user.zerodha_user_id,
                password=user.zerodha_password,
                totp_secret=user.zerodha_totp_secret,
                api_key=user.zerodha_api_key,
                api_secret=user.zerodha_api_secret
            )
            
            # Generate token (headless mode)
            token_data = await auth_automation.generate_access_token(headless=True)
            
            # Update user in database
            await db.users.update_one(
                {"user_id": user.user_id},
                {
                    "$set": {
                        "zerodha_access_token": token_data["access_token"],
                        "zerodha_request_token": token_data["request_token"],
                        "zerodha_token_generated_at": token_data["generated_at"],
                        "zerodha_token_expires_at": token_data["expires_at"],
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            
            # Clear user cache
            await cache_delete(f"user:{user.user_id}:*")
            
            logger.info(f"Successfully generated and stored token for user {user.user_id}")
            
        except Exception as e:
            logger.error(f"Failed to generate token for user {user.user_id}: {e}")
            # Don't raise exception in background task
    
    @staticmethod
    async def ensure_valid_token(user: UserInDB, db: AsyncIOMotorDatabase) -> UserInDB:
        """
        Ensure user has a valid Zerodha access token
        If token is invalid or expired, generate a new one
        
        Args:
            user: User object
            db: Database connection
            
        Returns:
            Updated user object with valid token
        """
        # Check if token exists and is valid
        is_valid = ZerodhaAuthAutomation.is_token_valid(
            user.zerodha_token_generated_at,
            user.zerodha_token_expires_at
        )
        
        if is_valid and user.zerodha_access_token:
            logger.info(f"Token is valid for user {user.user_id}")
            return user
        
        logger.info(f"Token is invalid or expired for user {user.user_id}, generating new token")
        
        # Generate new token synchronously (wait for it)
        try:
            auth_automation = ZerodhaAuthAutomation(
                user_id=user.zerodha_user_id,
                password=user.zerodha_password,
                totp_secret=user.zerodha_totp_secret,
                api_key=user.zerodha_api_key,
                api_secret=user.zerodha_api_secret
            )
            
            # Generate token
            token_data = await auth_automation.generate_access_token(headless=True)
            
            # Update user in database
            await db.users.update_one(
                {"user_id": user.user_id},
                {
                    "$set": {
                        "zerodha_access_token": token_data["access_token"],
                        "zerodha_request_token": token_data["request_token"],
                        "zerodha_token_generated_at": token_data["generated_at"],
                        "zerodha_token_expires_at": token_data["expires_at"],
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            
            # Clear user cache
            await cache_delete(f"user:{user.user_id}:*")
            
            # Fetch updated user
            updated_user_dict = await db.users.find_one({"user_id": user.user_id})
            updated_user = UserInDB(**updated_user_dict)
            
            logger.info(f"Successfully generated new token for user {user.user_id}")
            return updated_user
            
        except Exception as e:
            logger.error(f"Failed to generate token for user {user.user_id}: {e}")
            raise Exception(f"Failed to generate Zerodha access token: {str(e)}")
    
    @staticmethod
    def start_background_task(user: UserInDB, db: AsyncIOMotorDatabase):
        """
        Start background task for token generation
        
        Args:
            user: User object
            db: Database connection
        """
        # Create background task
        asyncio.create_task(TokenManager.generate_token_background(user, db))
        logger.info(f"Started background token generation task for user {user.user_id}")

