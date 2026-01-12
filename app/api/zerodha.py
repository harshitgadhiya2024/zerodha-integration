"""
Zerodha data API endpoints
"""
import logging
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.user import UserInDB
from app.utils.dependencies import get_current_active_user
from app.services.zerodha_service import ZerodhaService
from app.database.mongodb import get_database

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/zerodha", tags=["Zerodha Data"])


def get_zerodha_service(
    current_user: UserInDB = Depends(get_current_active_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
) -> ZerodhaService:
    """
    Dependency to get Zerodha service for current user
    Token validation and refresh is handled automatically
    """
    return ZerodhaService(current_user, db)


@router.get("/profile")
async def get_profile(
    use_cache: bool = Query(True, description="Use cached data if available"),
    zerodha_service: ZerodhaService = Depends(get_zerodha_service)
) -> Dict[str, Any]:
    """
    Get user profile from Zerodha
    
    Returns user profile information including:
    - User ID
    - User name
    - Email
    - Broker
    - User type
    """
    try:
        profile = await zerodha_service.get_profile(use_cache=use_cache)
        return profile
    except Exception as e:
        logger.error(f"Failed to get profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch profile: {str(e)}"
        )


@router.get("/holdings")
async def get_holdings(
    use_cache: bool = Query(True, description="Use cached data if available"),
    zerodha_service: ZerodhaService = Depends(get_zerodha_service)
) -> List[Dict[str, Any]]:
    """
    Get current holdings from Zerodha
    
    Returns list of holdings with:
    - Trading symbol
    - Quantity
    - Average price
    - Last price
    - P&L
    - Exchange
    - ISIN
    """
    try:
        holdings = await zerodha_service.get_holdings(use_cache=use_cache)
        return holdings
    except Exception as e:
        logger.error(f"Failed to get holdings: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch holdings: {str(e)}"
        )


@router.get("/positions")
async def get_positions(
    use_cache: bool = Query(True, description="Use cached data if available"),
    zerodha_service: ZerodhaService = Depends(get_zerodha_service)
) -> Dict[str, Any]:
    """
    Get current positions from Zerodha
    
    Returns positions data with:
    - Net positions
    - Day positions
    - Trading symbol
    - Quantity
    - Average price
    - Last price
    - P&L
    """
    try:
        positions = await zerodha_service.get_positions(use_cache=use_cache)
        return positions
    except Exception as e:
        logger.error(f"Failed to get positions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch positions: {str(e)}"
        )


@router.get("/funds")
async def get_funds(
    use_cache: bool = Query(True, description="Use cached data if available"),
    zerodha_service: ZerodhaService = Depends(get_zerodha_service)
) -> Dict[str, Any]:
    """
    Get funds and margins from Zerodha
    
    Returns funds data with:
    - Available cash
    - Available margin
    - Used margin
    - Equity margins
    - Commodity margins
    """
    try:
        funds = await zerodha_service.get_funds(use_cache=use_cache)
        return funds
    except Exception as e:
        logger.error(f"Failed to get funds: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch funds: {str(e)}"
        )


@router.get("/orders")
async def get_orders(
    use_cache: bool = Query(False, description="Use cached data if available"),
    zerodha_service: ZerodhaService = Depends(get_zerodha_service)
) -> List[Dict[str, Any]]:
    """
    Get all orders from Zerodha
    
    Returns list of orders with:
    - Order ID
    - Trading symbol
    - Exchange
    - Transaction type (BUY/SELL)
    - Quantity
    - Price
    - Status
    - Order type
    """
    try:
        orders = await zerodha_service.get_orders(use_cache=use_cache)
        return orders
    except Exception as e:
        logger.error(f"Failed to get orders: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch orders: {str(e)}"
        )


@router.get("/trades")
async def get_trades(
    use_cache: bool = Query(False, description="Use cached data if available"),
    zerodha_service: ZerodhaService = Depends(get_zerodha_service)
) -> List[Dict[str, Any]]:
    """
    Get all trades from Zerodha

    Returns list of executed trades with:
    - Trade ID
    - Order ID
    - Trading symbol
    - Exchange
    - Transaction type
    - Quantity
    - Price
    - Trade time
    """
    try:
        trades = await zerodha_service.get_trades(use_cache=use_cache)
        return trades
    except Exception as e:
        logger.error(f"Failed to get trades: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch trades: {str(e)}"
        )


@router.get("/instruments")
async def get_instruments(
    exchange: Optional[str] = Query(None, description="Exchange name (NSE, BSE, NFO, etc.)"),
    use_cache: bool = Query(True, description="Use cached data if available"),
    zerodha_service: ZerodhaService = Depends(get_zerodha_service)
) -> List[Dict[str, Any]]:
    """
    Get instruments list from Zerodha

    Query Parameters:
    - **exchange**: Optional exchange filter (NSE, BSE, NFO, CDS, BCD, MCX)

    Returns list of instruments with:
    - Instrument token
    - Exchange token
    - Trading symbol
    - Name
    - Expiry
    - Strike
    - Tick size
    - Lot size
    """
    try:
        instruments = await zerodha_service.get_instruments(exchange=exchange, use_cache=use_cache)
        return instruments
    except Exception as e:
        logger.error(f"Failed to get instruments: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch instruments: {str(e)}"
        )


@router.get("/portfolio")
async def get_portfolio(
    zerodha_service: ZerodhaService = Depends(get_zerodha_service)
) -> Dict[str, Any]:
    """
    Get complete portfolio summary

    Returns comprehensive portfolio data including:
    - Holdings
    - Positions
    - Funds
    - Summary statistics
    """
    try:
        # Fetch all data
        holdings = await zerodha_service.get_holdings(use_cache=True)
        positions = await zerodha_service.get_positions(use_cache=True)
        funds = await zerodha_service.get_funds(use_cache=True)

        # Calculate portfolio summary
        total_investment = sum(h.get('quantity', 0) * h.get('average_price', 0) for h in holdings)
        total_current_value = sum(h.get('quantity', 0) * h.get('last_price', 0) for h in holdings)
        total_pnl = total_current_value - total_investment
        total_pnl_percent = (total_pnl / total_investment * 100) if total_investment > 0 else 0

        # Get available funds
        equity_funds = funds.get('equity', {})
        available_cash = equity_funds.get('available', {}).get('cash', 0)
        available_margin = equity_funds.get('available', {}).get('live_balance', 0)

        return {
            "holdings": holdings,
            "positions": positions,
            "funds": funds,
            "summary": {
                "total_investment": total_investment,
                "total_current_value": total_current_value,
                "total_pnl": total_pnl,
                "total_pnl_percent": total_pnl_percent,
                "available_cash": available_cash,
                "available_margin": available_margin,
                "holdings_count": len(holdings),
                "positions_count": len(positions.get('net', []))
            }
        }
    except Exception as e:
        logger.error(f"Failed to get portfolio: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch portfolio: {str(e)}"
        )


@router.post("/cache/clear")
async def clear_cache(
    zerodha_service: ZerodhaService = Depends(get_zerodha_service)
):
    """
    Clear all cached Zerodha data for current user
    """
    try:
        await zerodha_service.invalidate_cache()
        return {"message": "Cache cleared successfully"}
    except Exception as e:
        logger.error(f"Failed to clear cache: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to clear cache: {str(e)}"
        )

