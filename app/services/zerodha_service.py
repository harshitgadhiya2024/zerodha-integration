"""
Zerodha API service layer for multi-user support
"""
import logging
from typing import Dict, List, Any, Optional
from kiteconnect import KiteConnect
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.models.user import UserInDB
from app.database.redis_client import cache_get, cache_set, cache_delete
from app.config import settings

logger = logging.getLogger(__name__)


class ZerodhaService:
    """Service class to interact with Zerodha API for a specific user"""

    def __init__(self, user: UserInDB, db: Optional[AsyncIOMotorDatabase] = None):
        """
        Initialize Zerodha service for a user

        Args:
            user: User object with Zerodha credentials
            db: Database connection (optional, for token refresh)
        """
        self.user = user
        self.db = db
        self.kite = KiteConnect(api_key=user.zerodha_api_key)

        # Set access token if available
        if user.zerodha_access_token:
            self.kite.set_access_token(user.zerodha_access_token)

    async def _ensure_valid_token(self):
        """
        Ensure the user has a valid access token
        Regenerates if expired or invalid
        """
        # Check if database connection is available
        if self.db is None:
            return

        from app.services.token_manager import TokenManager

        # Check and refresh token if needed
        updated_user = await TokenManager.ensure_valid_token(self.user, self.db)

        # Update user and kite instance
        if updated_user.zerodha_access_token != self.user.zerodha_access_token:
            self.user = updated_user
            self.kite.set_access_token(updated_user.zerodha_access_token)
            logger.info(f"Token refreshed for user {self.user.user_id}")
    
    def get_login_url(self) -> str:
        """
        Get Zerodha login URL for authentication
        
        Returns:
            Login URL string
        """
        return self.kite.login_url()
    
    async def generate_session(self, request_token: str) -> Dict[str, Any]:
        """
        Generate access token from request token
        
        Args:
            request_token: Request token from Zerodha callback
            
        Returns:
            Session data with access token
        """
        try:
            data = self.kite.generate_session(
                request_token,
                api_secret=self.user.zerodha_api_secret
            )
            
            # Set access token
            self.kite.set_access_token(data["access_token"])
            
            logger.info(f"Generated session for user {self.user.user_id}")
            return data
            
        except Exception as e:
            logger.error(f"Failed to generate session for user {self.user.user_id}: {e}")
            raise
    
    async def get_profile(self, use_cache: bool = True) -> Dict[str, Any]:
        """
        Get user profile from Zerodha

        Args:
            use_cache: Whether to use cached data

        Returns:
            Profile data
        """
        # Ensure valid token
        await self._ensure_valid_token()

        cache_key = f"user:{self.user.user_id}:profile"

        # Try cache first
        if use_cache:
            cached_data = await cache_get(cache_key)
            if cached_data:
                logger.debug(f"Retrieved profile from cache for user {self.user.user_id}")
                return cached_data

        try:
            profile = self.kite.profile()

            # Cache the result
            await cache_set(cache_key, profile, expire=settings.REDIS_CACHE_EXPIRE)

            logger.info(f"Retrieved profile for user {self.user.user_id}")
            return profile

        except Exception as e:
            logger.error(f"Failed to get profile for user {self.user.user_id}: {e}")
            raise
    
    async def get_holdings(self, use_cache: bool = True) -> List[Dict[str, Any]]:
        """
        Get holdings from Zerodha

        Args:
            use_cache: Whether to use cached data

        Returns:
            List of holdings
        """
        # Ensure valid token
        await self._ensure_valid_token()

        cache_key = f"user:{self.user.user_id}:holdings"

        # Try cache first
        if use_cache:
            cached_data = await cache_get(cache_key)
            if cached_data:
                logger.debug(f"Retrieved holdings from cache for user {self.user.user_id}")
                return cached_data

        try:
            holdings = self.kite.holdings()

            # Cache the result
            await cache_set(cache_key, holdings, expire=settings.REDIS_CACHE_EXPIRE)

            logger.info(f"Retrieved {len(holdings)} holdings for user {self.user.user_id}")
            return holdings

        except Exception as e:
            logger.error(f"Failed to get holdings for user {self.user.user_id}: {e}")
            raise

    async def get_positions(self, use_cache: bool = True) -> Dict[str, Any]:
        """
        Get positions from Zerodha

        Args:
            use_cache: Whether to use cached data

        Returns:
            Positions data
        """
        # Ensure valid token
        await self._ensure_valid_token()

        cache_key = f"user:{self.user.user_id}:positions"

        # Try cache first
        if use_cache:
            cached_data = await cache_get(cache_key)
            if cached_data:
                logger.debug(f"Retrieved positions from cache for user {self.user.user_id}")
                return cached_data

        try:
            positions = self.kite.positions()

            # Cache the result (shorter expiry for positions as they change frequently)
            await cache_set(cache_key, positions, expire=60)  # 1 minute

            logger.info(f"Retrieved positions for user {self.user.user_id}")
            return positions

        except Exception as e:
            logger.error(f"Failed to get positions for user {self.user.user_id}: {e}")
            raise

    async def get_funds(self, use_cache: bool = True) -> Dict[str, Any]:
        """
        Get funds/margins from Zerodha

        Args:
            use_cache: Whether to use cached data

        Returns:
            Funds data
        """
        # Ensure valid token
        await self._ensure_valid_token()

        cache_key = f"user:{self.user.user_id}:funds"

        # Try cache first
        if use_cache:
            cached_data = await cache_get(cache_key)
            if cached_data:
                logger.debug(f"Retrieved funds from cache for user {self.user.user_id}")
                return cached_data

        try:
            funds = self.kite.margins()

            # Cache the result
            await cache_set(cache_key, funds, expire=settings.REDIS_CACHE_EXPIRE)

            logger.info(f"Retrieved funds for user {self.user.user_id}")
            return funds

        except Exception as e:
            logger.error(f"Failed to get funds for user {self.user.user_id}: {e}")
            raise

    async def get_orders(self, use_cache: bool = False) -> List[Dict[str, Any]]:
        """
        Get orders from Zerodha

        Args:
            use_cache: Whether to use cached data

        Returns:
            List of orders
        """
        # Ensure valid token
        await self._ensure_valid_token()

        cache_key = f"user:{self.user.user_id}:orders"

        # Try cache first
        if use_cache:
            cached_data = await cache_get(cache_key)
            if cached_data:
                logger.debug(f"Retrieved orders from cache for user {self.user.user_id}")
                return cached_data

        try:
            orders = self.kite.orders()

            # Cache the result (shorter expiry)
            await cache_set(cache_key, orders, expire=30)  # 30 seconds

            logger.info(f"Retrieved {len(orders)} orders for user {self.user.user_id}")
            return orders

        except Exception as e:
            logger.error(f"Failed to get orders for user {self.user.user_id}: {e}")
            raise

    async def get_trades(self, use_cache: bool = False) -> List[Dict[str, Any]]:
        """
        Get trades from Zerodha

        Args:
            use_cache: Whether to use cached data

        Returns:
            List of trades
        """
        # Ensure valid token
        await self._ensure_valid_token()

        cache_key = f"user:{self.user.user_id}:trades"

        # Try cache first
        if use_cache:
            cached_data = await cache_get(cache_key)
            if cached_data:
                logger.debug(f"Retrieved trades from cache for user {self.user.user_id}")
                return cached_data

        try:
            trades = self.kite.trades()

            # Cache the result (shorter expiry)
            await cache_set(cache_key, trades, expire=30)  # 30 seconds

            logger.info(f"Retrieved {len(trades)} trades for user {self.user.user_id}")
            return trades

        except Exception as e:
            logger.error(f"Failed to get trades for user {self.user.user_id}: {e}")
            raise

    async def get_instruments(self, exchange: Optional[str] = None, use_cache: bool = True) -> List[Dict[str, Any]]:
        """
        Get instruments from Zerodha

        Args:
            exchange: Exchange name (NSE, BSE, NFO, etc.)
            use_cache: Whether to use cached data

        Returns:
            List of instruments
        """
        # Ensure valid token
        await self._ensure_valid_token()

        cache_key = f"user:{self.user.user_id}:instruments:{exchange or 'all'}"

        # Try cache first
        if use_cache:
            cached_data = await cache_get(cache_key)
            if cached_data:
                logger.debug(f"Retrieved instruments from cache for user {self.user.user_id}")
                return cached_data

        try:
            if exchange:
                instruments = self.kite.instruments(exchange)
            else:
                instruments = self.kite.instruments()

            # Cache the result (longer expiry as instruments don't change often)
            await cache_set(cache_key, instruments, expire=3600)  # 1 hour

            logger.info(f"Retrieved {len(instruments)} instruments for user {self.user.user_id}")
            return instruments

        except Exception as e:
            logger.error(f"Failed to get instruments for user {self.user.user_id}: {e}")
            raise

    async def invalidate_cache(self):
        """
        Invalidate all cached data for this user
        """
        from app.database.redis_client import cache_clear_user
        await cache_clear_user(self.user.user_id)
        logger.info(f"Invalidated cache for user {self.user.user_id}")

